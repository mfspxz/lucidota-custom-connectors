#!/usr/bin/env python3
"""Stdio MCP client for the local REA server (custom.rea-local).

REA (Reverse Engineer Anything, morluto/rea, npm package rea-agents
7.0.0, MIT) runs as a local child process over stdio MCP. There is no
account, no API key and no credential: REA is local-only. This client
manages the child process and its JSON-RPC exchange.

Server command follows upstream's manual stdio registration
(rea/docs/getting-started/installation.md, "MCP Registry" / manual
stdio configuration): the absolute Node runtime plus the standing
installation's entry script with the `mcp` command:

  /usr/bin/node \
    ~/workspace/rea-lab/rea-runtime/node_modules/rea-agents/scripts/rea.mjs mcp

Override with REA_MCP_CMD (space-separated). Working directory is the
standing installation root (REA_RUNTIME_DIR), per upstream: client
starts use the installation directly without package resolution in
the client's working directory.

Usage:
  client.py list-tools [--full]
  client.py call-tool --name <tool> --arguments-file <path-to-json>
  client.py call-tool --name <tool> --arguments-json '<json object>'

Only tools named in ALLOWED_TOOLS (reviewed against rea-agents
7.0.0's live catalog, 2026-12-05) can be called. A tool the server
adds in a later version stays blocked until it is reviewed and added.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONNECTOR_DIR = os.path.dirname(HERE)
REA_RUNTIME_DIR = os.path.expanduser("~/workspace/rea-lab/rea-runtime")
NODE_BIN = "/usr/bin/node"
REA_ENTRY = os.path.join(
    REA_RUNTIME_DIR, "node_modules", "rea-agents", "scripts", "rea.mjs"
)
DEFAULT_CMD = [NODE_BIN, REA_ENTRY, "mcp"]

# Reviewed tool names from the rea-agents 7.0.0 catalog (tools/list,
# 2026-12-05). Populated after the discovery run; see
# tools-catalog.json in this connector directory for the full record.
ALLOWED_TOOLS = {
    "address_name",
    "address_to_file_offset",
    "analyze_function",
    "analyze_javascript_application",
    "analyze_swift_types",
    "audit_release_exposure",
    "batch_decompile",
    "binary_overview",
    "binary_session",
    "build_call_path",
    "build_reconstruction_obligation_ledger",
    "close_binary",
    "compare_application_versions",
    "compare_artifacts",
    "compare_bundles",
    "compare_functions",
    "compare_javascript_export_shapes",
    "compare_managed_members",
    "compare_process_captures",
    "compare_source_to_bundle",
    "compare_static_and_observed_endpoints",
    "compare_wasm_interfaces",
    "compare_web_captures",
    "compare_web_screenshots",
    "current_address",
    "current_document",
    "current_procedure",
    "decode_android_resources",
    "decode_interface_builder",
    "decode_signal_recording",
    "decompile_all",
    "decompile_jeb_item",
    "demangle_swift",
    "evaluate_reconstruction_coverage",
    "export_environment_bundle",
    "export_evidence_bundle",
    "export_web_scripts",
    "extract_artifact",
    "extract_firmware",
    "extract_uefi_firmware",
    "find_changed_behavior",
    "find_xrefs_to_name",
    "get_call_graph",
    "get_evidence_bundle",
    "get_navigation_context",
    "get_objc_classes",
    "get_objc_protocols",
    "goto_address",
    "guided_workflows",
    "identify_flutter_build",
    "inspect_adb_client",
    "inspect_adb_device",
    "inspect_adb_display",
    "inspect_adb_package",
    "inspect_adb_window",
    "inspect_address_context",
    "inspect_analysis_settings",
    "inspect_analysis_view",
    "inspect_android_class",
    "inspect_android_jni_bindings",
    "inspect_android_method",
    "inspect_android_package",
    "inspect_api_contract",
    "inspect_apk_signature",
    "inspect_apktool_client",
    "inspect_apple_ips",
    "inspect_artifact",
    "inspect_asset_catalog",
    "inspect_binary_hardening",
    "inspect_binary_layout",
    "inspect_byte_entropy",
    "inspect_dart_aot",
    "inspect_deb_package",
    "inspect_desktop_application",
    "inspect_devicetree",
    "inspect_dwarf_units",
    "inspect_electron_fuses",
    "inspect_elf_debug_link",
    "inspect_elf_dependencies",
    "inspect_elf_notes",
    "inspect_elf_unwind_ranges",
    "inspect_erlang_beam",
    "inspect_esp_nvs",
    "inspect_evm_interface",
    "inspect_firmware_regions",
    "inspect_firmware_vector_table",
    "inspect_go_binary",
    "inspect_gpu_code_objects",
    "inspect_il2cpp_metadata",
    "inspect_jeb_client",
    "inspect_kernel_build_config",
    "inspect_kernel_module",
    "inspect_keyed_archive",
    "inspect_labview_artifact",
    "inspect_macho",
    "inspect_macho_function_starts",
    "inspect_managed_artifact",
    "inspect_managed_members",
    "inspect_managed_native_boundaries",
    "inspect_maven_gradle_metadata",
    "inspect_model_artifact",
    "inspect_native_api",
    "inspect_native_data_type",
    "inspect_native_dispatch_metadata",
    "inspect_native_exports",
    "inspect_native_initializers",
    "inspect_native_instruction",
    "inspect_native_load_image",
    "inspect_ntfs_journal",
    "inspect_nuget_nupkg",
    "inspect_oci_image_layout",
    "inspect_packet_capture",
    "inspect_packet_fields",
    "inspect_pcap_capture",
    "inspect_pcap_client",
    "inspect_pe_certificates",
    "inspect_pe_imports",
    "inspect_pe_load_config",
    "inspect_pe_overlay",
    "inspect_pe_resources",
    "inspect_pe_unwind_ranges",
    "inspect_playwright_trace",
    "inspect_plist",
    "inspect_python_pyc",
    "inspect_recorded_crash",
    "inspect_rust_binary",
    "inspect_signal_decoders",
    "inspect_signature",
    "inspect_sqlite_database",
    "inspect_uefi_firmware",
    "inspect_uefi_nvram",
    "inspect_v8_code_cache",
    "inspect_vsix_package",
    "inspect_wasm_artifact",
    "inspect_web_event_listeners",
    "inspect_web_network_capture",
    "inspect_windows_shortcut",
    "inspect_with_objdump",
    "inspect_yara_matches",
    "list_adb_devices",
    "list_adb_directory",
    "list_adb_features",
    "list_adb_packages",
    "list_adb_processes",
    "list_adb_services",
    "list_architectures",
    "list_bookmarks",
    "list_documents",
    "list_javascript_runtime_targets",
    "list_jeb_units",
    "list_names",
    "list_procedures",
    "list_segments",
    "list_strings",
    "list_unknowns",
    "match_native_functions",
    "next_address",
    "open_binary",
    "open_bundle_resources",
    "open_jeb_project",
    "prev_address",
    "procedure_address",
    "procedure_assembly",
    "procedure_callees",
    "procedure_callers",
    "procedure_info",
    "procedure_pseudo_code",
    "procedure_references",
    "project_android_application_graph",
    "project_apple_application_graph",
    "project_harmony_application_graph",
    "project_managed_application_graph",
    "read_adb_setting",
    "read_bytes",
    "read_function_instructions",
    "read_guidance_section",
    "record_unknown",
    "recover_javascript_sources",
    "reset_investigation",
    "resolve_adb_packages",
    "resolve_containing_procedure",
    "resolve_native_call_targets",
    "search_android_classes",
    "search_bytes",
    "search_guidance",
    "search_procedures",
    "search_strings",
    "trace_android_references",
    "trace_application_feature",
    "trace_call_path",
    "trace_dylib_resolution",
    "trace_feature",
    "trace_javascript_semantics",
    "trace_web_module_imports",
    "trace_web_source_location",
    "update_unknown",
    "verify_managed_native_boundaries",
    "verify_reconstruction",
    "verify_unknown_resolution",
    "xrefs",
}


class McpStdio:
    def __init__(self, cmd, cwd):
        self.proc = subprocess.Popen(
            cmd, cwd=cwd,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, bufsize=1,
        )
        self._id = 0

    def _send(self, obj):
        self.proc.stdin.write(json.dumps(obj) + "\n")
        self.proc.stdin.flush()

    def _read_msg(self):
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"server closed stdout. stderr tail: {err[-3000:]}")
        return json.loads(line)

    def request(self, method, params=None):
        self._id += 1
        rid = self._id
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})
        while True:
            msg = self._read_msg()
            if msg.get("id") == rid:
                if "error" in msg:
                    raise RuntimeError(f"JSON-RPC error: {json.dumps(msg['error'])[:1000]}")
                return msg.get("result")

    def notify(self, method, params=None):
        self._send({"jsonrpc": "2.0", "method": method, "params": params or {}})

    def handshake(self):
        result = self.request("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "custom.rea-local-client", "version": "1.0.0"},
        })
        self.notify("notifications/initialized")
        return result

    def list_all_tools(self):
        tools = []
        cursor = None
        while True:
            params = {"cursor": cursor} if cursor else {}
            page = self.request("tools/list", params)
            tools.extend(page.get("tools", []))
            cursor = page.get("nextCursor")
            if not cursor:
                break
        return tools

    def call_tool(self, name, arguments):
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=15)
        except Exception:
            self.proc.kill()


def summarize(result):
    """Trim bulky payloads for terminal display; keep text + structure."""
    if not isinstance(result, dict):
        return result
    out = dict(result)
    content = out.get("content")
    if isinstance(content, list):
        trimmed = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "image":
                trimmed.append({"type": "image", "mimeType": item.get("mimeType"),
                                "data": f"<{len(item.get('data', ''))} base64 chars>"})
            elif isinstance(item, dict) and item.get("type") == "text" \
                    and len(item.get("text", "")) > 20000:
                trimmed.append({"type": "text",
                                "text": item["text"][:20000] + "\n<... truncated for display ...>"})
            else:
                trimmed.append(item)
        out["content"] = trimmed
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    lt = sub.add_parser("list-tools")
    lt.add_argument("--full", action="store_true",
                    help="print full tool records including input schemas")
    ct = sub.add_parser("call-tool")
    ct.add_argument("--name", required=True)
    ct.add_argument("--arguments-file")
    ct.add_argument("--arguments-json")
    args = ap.parse_args()

    cmd = os.environ.get("REA_MCP_CMD", "").split() or DEFAULT_CMD
    client = McpStdio(cmd, REA_RUNTIME_DIR)
    try:
        init = client.handshake()
        if args.cmd == "list-tools":
            tools = client.list_all_tools()
            if args.full:
                print(json.dumps({"serverInfo": init.get("serverInfo"),
                                  "protocolVersion": init.get("protocolVersion"),
                                  "tools": tools}, indent=2))
            else:
                print(json.dumps({"serverInfo": init.get("serverInfo"),
                                  "protocolVersion": init.get("protocolVersion"),
                                  "toolCount": len(tools),
                                  "tools": [{"name": t.get("name"),
                                             "description": (t.get("description") or "")[:300]}
                                            for t in tools]}, indent=2))
        else:
            if args.name not in ALLOWED_TOOLS:
                print(f"tool not in ALLOWED_TOOLS for custom.rea-local: {args.name}",
                      file=sys.stderr)
                return 2
            if args.arguments_file:
                with open(args.arguments_file) as f:
                    arguments = json.load(f)
            elif args.arguments_json:
                arguments = json.loads(args.arguments_json)
            else:
                arguments = {}
            result = client.call_tool(args.name, arguments)
            print(json.dumps(summarize(result), indent=2))
            if isinstance(result, dict) and result.get("isError"):
                return 1
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
