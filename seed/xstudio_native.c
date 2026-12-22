/*
 * X Studio Native Preview — a build-time C seed for the next independent UI path.
 *
 * This is NOT the full X Studio and NOT an X-written/self-hosted UI.  It is a
 * small native Win32 workbench that edits X source and asks the independent
 * native xseed.exe (no CPython/Tk in the application's runtime path) to emit a
 * PE32+.  The GUI itself is written in C, built with existing GCC/UCRT/Win32.
 * The compiler it invokes still supports only the ADR-0039 bounded subset.
 */
#define WIN32_LEAN_AND_MEAN
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <commdlg.h>
#include <shellapi.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#define XN_WIDTH 1280
#define XN_HEIGHT 860
#define XN_PAD 24
#define XN_BODY_Y 168
#define XN_BUTTON_Y 82
#define XN_BUTTON_H 36
#define XN_CLASS L"XStudioNativePreviewSeed"
#define XN_TITLE L"X Studio · Native Preview"

enum {
    ID_RUN = 101,
    ID_OPEN,
    ID_SAVE,
    ID_SAVE_AS,
    ID_NEW,
    ID_SOURCE,
    ID_OUTPUT
};

typedef struct {
    WCHAR *data;
    size_t len;
    size_t cap;
} WStr;

static HINSTANCE g_inst;
static HWND g_main, g_source, g_output;
static HFONT g_ui, g_ui_bold, g_title, g_logo, g_editor;
static HBRUSH g_bg, g_edit_bg, g_out_bg, g_logo_bg, g_button_bg, g_button_primary;
static HPEN g_button_border, g_button_primary_border;
static WCHAR g_path[32768] = L"";
static WCHAR g_report_path[32768] = L"";
static WCHAR g_open_path[32768] = L"";
static WCHAR g_output_path[32768] = L"";
static BOOL g_dirty = FALSE;
static BOOL g_suppress_change = FALSE;
static BOOL g_auto_run = FALSE;
static BOOL g_busy = FALSE;

static const WCHAR g_default_source[] =
    L"#xiflook<>\r\n"
    L"## X Studio Native Preview · xseed 0.2.0\r\n"
    L"## F5 编译并运行。这是原生路径的限域预览，不是完整 X Studio。\r\n"
    L"printif(\"Hello from X Studio Native (xseed 0.2.0)!\")\r\n"
    L"sum = 0\r\n"
    L"i = 1\r\n"
    L"while i <= 5:\r\n"
    L"    sum = sum + i\r\n"
    L"    i = i + 1\r\n"
    L"printif(\"sum 1..5 = \")\r\n"
    L"printif(sum)\r\n";

static void copy_w(WCHAR *dst, size_t cap, const WCHAR *src)
{
    if (cap == 0) return;
    if (src == NULL) src = L"";
    wcsncpy(dst, src, cap - 1);
    dst[cap - 1] = 0;
}

static void w_init(WStr *b)
{
    b->cap = 256;
    b->len = 0;
    b->data = (WCHAR *)calloc(b->cap, sizeof(WCHAR));
}

static void w_reserve(WStr *b, size_t extra)
{
    size_t need = b->len + extra + 1;
    if (need <= b->cap) return;
    size_t cap = b->cap;
    while (cap < need) cap *= 2;
    WCHAR *p = (WCHAR *)realloc(b->data, cap * sizeof(WCHAR));
    if (p == NULL) {
        free(b->data);
        b->data = NULL;
        b->len = b->cap = 0;
        return;
    }
    b->data = p;
    b->cap = cap;
}

static void w_append(WStr *b, const WCHAR *s)
{
    if (b->data == NULL || s == NULL) return;
    size_t n = wcslen(s);
    w_reserve(b, n);
    if (b->data == NULL) return;
    memcpy(b->data + b->len, s, (n + 1) * sizeof(WCHAR));
    b->len += n;
}

static void w_appendf(WStr *b, const WCHAR *fmt, ...)
{
    WCHAR tmp[2048];
    va_list ap;
    va_start(ap, fmt);
    int n = _vsnwprintf(tmp, (int)(sizeof(tmp) / sizeof(tmp[0])) - 1, fmt, ap);
    va_end(ap);
    tmp[(sizeof(tmp) / sizeof(tmp[0])) - 1] = 0;
    if (n < 0) {
        w_append(b, L"[diagnostic text too long]");
        return;
    }
    w_append(b, tmp);
}

/* EDIT controls want CRLF; compiler/program logs use LF. */
static void w_append_lines(WStr *b, const WCHAR *s)
{
    if (b->data == NULL) return;
    if (s == NULL) return;
    for (size_t i = 0; s[i] != 0; ++i) {
        WCHAR one[3] = {0, 0, 0};
        if (s[i] == L'\n' && (i == 0 || s[i - 1] != L'\r')) {
            one[0] = L'\r';
            one[1] = L'\n';
        } else {
            one[0] = s[i];
        }
        w_append(b, one);
    }
}

static WCHAR *w_dup(const WCHAR *s)
{
    if (s == NULL) s = L"";
    size_t n = wcslen(s) + 1;
    WCHAR *p = (WCHAR *)malloc(n * sizeof(WCHAR));
    if (p != NULL) memcpy(p, s, n * sizeof(WCHAR));
    return p;
}

static WCHAR *utf8_to_wide(const char *src, size_t len)
{
    size_t off = 0;
    if (len >= 3 && (unsigned char)src[0] == 0xEF &&
        (unsigned char)src[1] == 0xBB && (unsigned char)src[2] == 0xBF) {
        off = 3;
    }
    int inlen = (int)(len - off);
    WCHAR *out;
    if (inlen == 0) {
        out = (WCHAR *)calloc(1, sizeof(WCHAR));
        return out;
    }
    int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                                src + off, inlen, NULL, 0);
    if (n <= 0) return NULL;
    out = (WCHAR *)calloc((size_t)n + 1, sizeof(WCHAR));
    if (out == NULL) return NULL;
    if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                            src + off, inlen, out, n) <= 0) {
        free(out);
        return NULL;
    }
    out[n] = 0;
    return out;
}

static char *wide_to_utf8(const WCHAR *src, size_t *outlen)
{
    if (src == NULL) src = L"";
    int inlen = (int)wcslen(src);
    if (inlen == 0) {
        char *empty = (char *)calloc(1, 1);
        if (outlen) *outlen = 0;
        return empty;
    }
    int n = WideCharToMultiByte(CP_UTF8, 0, src, inlen, NULL, 0, NULL, NULL);
    if (n <= 0) return NULL;
    char *out = (char *)calloc((size_t)n + 1, 1);
    if (out == NULL) return NULL;
    if (WideCharToMultiByte(CP_UTF8, 0, src, inlen, out, n, NULL, NULL) <= 0) {
        free(out);
        return NULL;
    }
    if (outlen) *outlen = (size_t)n;
    return out;
}

static WCHAR *read_file_wide(const WCHAR *path)
{
    HANDLE h = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                           NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) return NULL;
    LARGE_INTEGER size;
    if (!GetFileSizeEx(h, &size) || size.QuadPart < 0 || size.QuadPart > 16 * 1024 * 1024) {
        CloseHandle(h);
        return NULL;
    }
    size_t len = (size_t)size.QuadPart;
    char *raw = (char *)calloc(len + 1, 1);
    if (raw == NULL) {
        CloseHandle(h);
        return NULL;
    }
    size_t got = 0;
    while (got < len) {
        DWORD chunk = (DWORD)((len - got) > 0x7FFFFFFFU ? 0x7FFFFFFFU : (len - got));
        DWORD n = 0;
        if (!ReadFile(h, raw + got, chunk, &n, NULL) || n == 0) {
            free(raw);
            CloseHandle(h);
            return NULL;
        }
        got += n;
    }
    CloseHandle(h);
    WCHAR *out = utf8_to_wide(raw, len);
    free(raw);
    return out;
}

static BOOL write_file_wide(const WCHAR *path, const WCHAR *text)
{
    size_t len = 0;
    char *bytes = wide_to_utf8(text, &len);
    if (bytes == NULL) return FALSE;
    HANDLE h = CreateFileW(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS,
                           FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) {
        free(bytes);
        return FALSE;
    }
    size_t sent = 0;
    BOOL ok = TRUE;
    while (sent < len) {
        DWORD chunk = (DWORD)((len - sent) > 0x7FFFFFFFU ? 0x7FFFFFFFU : (len - sent));
        DWORD n = 0;
        if (!WriteFile(h, bytes + sent, chunk, &n, NULL) || n == 0) {
            ok = FALSE;
            break;
        }
        sent += n;
    }
    CloseHandle(h);
    free(bytes);
    return ok;
}

static WCHAR *get_editor_text(HWND edit)
{
    LRESULT len = SendMessageW(edit, WM_GETTEXTLENGTH, 0, 0);
    if (len < 0) return NULL;
    WCHAR *buf = (WCHAR *)calloc((size_t)len + 1, sizeof(WCHAR));
    if (buf == NULL) return NULL;
    SendMessageW(edit, WM_GETTEXT, (WPARAM)len + 1, (LPARAM)buf);
    return buf;
}

static void show_error(const WCHAR *text)
{
    MessageBoxW(g_main, text, L"X Studio Native Preview", MB_OK | MB_ICONWARNING);
}

static void get_exe_dir(WCHAR *out, size_t cap)
{
    DWORD n = GetModuleFileNameW(NULL, out, (DWORD)cap);
    if (n == 0 || n >= cap) {
        copy_w(out, cap, L".");
        return;
    }
    WCHAR *slash = wcsrchr(out, L'\\');
    if (slash != NULL) *slash = 0;
}

static BOOL file_exists(const WCHAR *path)
{
    DWORD a = GetFileAttributesW(path);
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}

static void resolve_xseed(WCHAR *out, size_t cap)
{
    DWORD n = GetEnvironmentVariableW(L"XSEED_EXE", out, (DWORD)cap);
    if (n > 0 && n < cap && file_exists(out)) return;
    WCHAR dir[32768];
    get_exe_dir(dir, 32768);
    static const WCHAR *names[] = {
        L"\\xseed.exe",
        L"\\xseed-0.2.0-flow-win64.exe",
        L"\\..\\dist\\xseed-0.2.0-flow-win64.exe"
    };
    for (size_t i = 0; i < sizeof(names) / sizeof(names[0]); ++i) {
        _snwprintf(out, cap - 1, L"%ls%ls", dir, names[i]);
        out[cap - 1] = 0;
        if (file_exists(out)) return;
    }
    out[0] = 0;
}

static void cache_dir(WCHAR *out, size_t cap)
{
    DWORD n = GetEnvironmentVariableW(L"XSTUDIO_NATIVE_TMP", out, (DWORD)cap);
    if (n == 0 || n >= cap) {
        WCHAR dir[32768];
        get_exe_dir(dir, 32768);
        _snwprintf(out, cap - 1, L"%ls\\native-preview-cache", dir);
        out[cap - 1] = 0;
    }
    CreateDirectoryW(out, NULL);
}

static void set_output_text(const WCHAR *text)
{
    SetWindowTextW(g_output, text);
}

static void finish_report(const WCHAR *text)
{
    if (g_report_path[0] != 0) write_file_wide(g_report_path, text);
}

static void update_title(void)
{
    WCHAR title[1024];
    if (g_path[0] != 0) {
        const WCHAR *leaf = wcsrchr(g_path, L'\\');
        leaf = leaf ? leaf + 1 : g_path;
        _snwprintf(title, 1023, L"%ls%ls — %ls", g_dirty ? L"● " : L"", leaf, XN_TITLE);
    } else {
        _snwprintf(title, 1023, L"%ls未命名.x — %ls", g_dirty ? L"● " : L"", XN_TITLE);
    }
    title[1023] = 0;
    SetWindowTextW(g_main, title);
}

static void set_source_text(const WCHAR *text, BOOL mark_clean)
{
    g_suppress_change = TRUE;
    SetWindowTextW(g_source, text);
    g_suppress_change = FALSE;
    if (mark_clean) g_dirty = FALSE;
    else g_dirty = TRUE;
    update_title();
}

static BOOL load_path_into_editor(const WCHAR *path)
{
    WCHAR *text = read_file_wide(path);
    if (text == NULL) {
        show_error(L"无法打开 X 源文件（须为 UTF-8、不超过 16 MiB）。");
        return FALSE;
    }
    /* Windows EDIT renders bare LF as one run-together line.  Normalize for
       display/editing; saved files are UTF-8 with CRLF line endings. */
    WStr display;
    w_init(&display);
    w_append_lines(&display, text);
    free(text);
    text = display.data;
    if (text == NULL) return FALSE;
    copy_w(g_path, sizeof(g_path) / sizeof(g_path[0]), path);
    set_source_text(text, TRUE);
    free(text);
    WCHAR msg[2048];
    _snwprintf(msg, 2047, L"已打开：%ls\r\n\r\n按 F5 由独立 xseed 原生编译并运行当前文本。\r\n这是限域原生预览，不是完整 X Studio。", path);
    msg[2047] = 0;
    set_output_text(msg);
    return TRUE;
}

static BOOL write_current_to_path(const WCHAR *path, BOOL announce)
{
    WCHAR *text = get_editor_text(g_source);
    if (text == NULL) return FALSE;
    BOOL ok = write_file_wide(path, text);
    free(text);
    if (!ok) {
        show_error(L"保存失败，请检查目标路径和写权限。");
        return FALSE;
    }
    copy_w(g_path, sizeof(g_path) / sizeof(g_path[0]), path);
    g_dirty = FALSE;
    update_title();
    if (announce) {
        WCHAR msg[2048];
        _snwprintf(msg, 2047, L"已保存：%ls\r\n", path);
        msg[2047] = 0;
        set_output_text(msg);
    }
    return TRUE;
}

static BOOL command_save_as(void)
{
    WCHAR path[32768];
    path[0] = 0;
    if (g_path[0] != 0) copy_w(path, 32768, g_path);
    OPENFILENAMEW ofn;
    ZeroMemory(&ofn, sizeof(ofn));
    ofn.lStructSize = sizeof(ofn);
    ofn.hwndOwner = g_main;
    ofn.lpstrFilter = L"X 源文件 (*.x)\0*.x\0所有文件 (*.*)\0*.*\0\0";
    ofn.nFilterIndex = 1;
    ofn.lpstrFile = path;
    ofn.nMaxFile = 32768;
    ofn.lpstrTitle = L"X Studio Native · 另存为";
    ofn.Flags = OFN_PATHMUSTEXIST | OFN_OVERWRITEPROMPT | OFN_HIDEREADONLY | OFN_NOCHANGEDIR;
    ofn.lpstrDefExt = L"x";
    if (!GetSaveFileNameW(&ofn)) return FALSE;
    return write_current_to_path(path, TRUE);
}

static BOOL command_save(void)
{
    if (g_path[0] == 0) return command_save_as();
    return write_current_to_path(g_path, TRUE);
}

static BOOL maybe_discard(void)
{
    if (!g_dirty) return TRUE;
    int r = MessageBoxW(g_main,
        L"当前 X 源文本尚未保存。\n\n“是”保存后继续；“否”放弃本轮更改；“取消”留在编辑器。",
        L"X Studio Native Preview", MB_YESNOCANCEL | MB_ICONQUESTION);
    if (r == IDCANCEL) return FALSE;
    if (r == IDYES) return command_save();
    return TRUE;
}

static void command_open(void)
{
    if (!maybe_discard()) return;
    WCHAR path[32768];
    path[0] = 0;
    OPENFILENAMEW ofn;
    ZeroMemory(&ofn, sizeof(ofn));
    ofn.lStructSize = sizeof(ofn);
    ofn.hwndOwner = g_main;
    ofn.lpstrFilter = L"X 源文件 (*.x)\0*.x\0所有文件 (*.*)\0*.*\0\0";
    ofn.nFilterIndex = 1;
    ofn.lpstrFile = path;
    ofn.nMaxFile = 32768;
    ofn.lpstrTitle = L"X Studio Native · 打开 X 源文件";
    ofn.Flags = OFN_PATHMUSTEXIST | OFN_FILEMUSTEXIST | OFN_HIDEREADONLY | OFN_NOCHANGEDIR;
    if (GetOpenFileNameW(&ofn)) load_path_into_editor(path);
}

static void command_new(void)
{
    if (!maybe_discard()) return;
    g_path[0] = 0;
    set_source_text(g_default_source, TRUE);
    set_output_text(L"新缓冲区 · 按 F5 编译并运行当前 X 文本。\r\n这是原生路径的限域预览：尚无 dif、浮点、loint、字符串变量、list、C/Python 或完整 UI。");
}

/*
 * Redirect both child stdout/stderr to a cache file; wait with a bound and
 * return the captured UTF-8 as a wide string.  No shell, Python or CRT helper
 * is involved in the native application's path.
 */
static BOOL run_capture(const WCHAR *application, WCHAR *cmdline,
                        const WCHAR *log_path, DWORD timeout_ms,
                        DWORD *exit_code, BOOL *timed_out, DWORD *last_error,
                        WCHAR **log_text)
{
    *exit_code = 0xFFFFFFFFU;
    *timed_out = FALSE;
    *last_error = 0;
    *log_text = NULL;
    SECURITY_ATTRIBUTES sa;
    ZeroMemory(&sa, sizeof(sa));
    sa.nLength = sizeof(sa);
    sa.bInheritHandle = TRUE;
    HANDLE hlog = CreateFileW(log_path, GENERIC_WRITE | GENERIC_READ,
                              FILE_SHARE_READ | FILE_SHARE_WRITE, &sa,
                              CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hlog == INVALID_HANDLE_VALUE) {
        *last_error = GetLastError();
        return FALSE;
    }
    HANDLE hnul = CreateFileW(L"NUL", GENERIC_READ,
                              FILE_SHARE_READ | FILE_SHARE_WRITE, &sa,
                              OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    STARTUPINFOW si;
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdOutput = hlog;
    si.hStdError = hlog;
    si.hStdInput = hnul == INVALID_HANDLE_VALUE ? NULL : hnul;
    PROCESS_INFORMATION pi;
    ZeroMemory(&pi, sizeof(pi));
    BOOL created = CreateProcessW(application, cmdline, NULL, NULL, TRUE,
                                  CREATE_NO_WINDOW, NULL, NULL, &si, &pi);
    DWORD create_error = created ? 0 : GetLastError();
    CloseHandle(hlog);
    if (hnul != INVALID_HANDLE_VALUE) CloseHandle(hnul);
    if (!created) {
        *last_error = create_error;
        return FALSE;
    }
    DWORD wait = WaitForSingleObject(pi.hProcess, timeout_ms);
    if (wait == WAIT_TIMEOUT) {
        *timed_out = TRUE;
        TerminateProcess(pi.hProcess, 1);
        WaitForSingleObject(pi.hProcess, 3000);
        *exit_code = 1;
    } else if (wait == WAIT_FAILED) {
        *last_error = GetLastError();
        TerminateProcess(pi.hProcess, 1);
        WaitForSingleObject(pi.hProcess, 3000);
    } else {
        GetExitCodeProcess(pi.hProcess, exit_code);
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    WCHAR *captured = read_file_wide(log_path);
    if (captured == NULL) captured = w_dup(L"");
    *log_text = captured;
    return TRUE;
}

static void command_run(void)
{
    if (g_busy) return;
    g_busy = TRUE;
    set_output_text(L"正在准备 X 源文本…\r\n");
    WCHAR *source = get_editor_text(g_source);
    if (source == NULL) {
        set_output_text(L"读取编辑器文本失败。\r\n");
        finish_report(g_output ? L"读取编辑器文本失败。\r\n" : L"");
        g_busy = FALSE;
        return;
    }
    WCHAR cache[32768], src_path[32768], log_path[32768];
    WCHAR exe_path[32768], seed[32768], cmd[32768];
    cache_dir(cache, 32768);
    DWORD pid = GetCurrentProcessId();
    if (g_output_path[0] != 0) {
        copy_w(exe_path, 32768, g_output_path);
    } else {
        _snwprintf(exe_path, 32767, L"%ls\\run-%lu.exe", cache, (unsigned long)pid);
        exe_path[32767] = 0;
    }
    _snwprintf(src_path, 32767, L"%ls\\buffer-%lu.x", cache, (unsigned long)pid);
    _snwprintf(log_path, 32767, L"%ls\\capture-%lu.log", cache, (unsigned long)pid);
    src_path[32767] = log_path[32767] = 0;
    resolve_xseed(seed, 32768);
    WStr report;
    w_init(&report);
    if (seed[0] == 0) {
        w_append(&report, L"找不到独立原生种子 xseed.exe。\r\n请将 xseed-0.2.0-flow-win64.exe 放在本程序同目录，或设置 XSEED_EXE。\r\n");
        SetWindowTextW(g_output, report.data);
        finish_report(report.data);
        free(report.data);
        free(source);
        g_busy = FALSE;
        return;
    }
    set_output_text(L"正在由独立 xseed 原生编译 X …\r\n");
    if (!write_file_wide(src_path, source)) {
        w_append(&report, L"无法写入原生预览缓存源文件，请检查目录写权限。\r\n");
        SetWindowTextW(g_output, report.data);
        finish_report(report.data);
        free(report.data);
        free(source);
        g_busy = FALSE;
        return;
    }
    free(source);
    _snwprintf(cmd, 32767, L"\"%ls\" build \"%ls\" -o \"%ls\"", seed, src_path, exe_path);
    cmd[32767] = 0;
    DWORD code = 0, err = 0;
    BOOL timed_out = FALSE;
    WCHAR *log_text = NULL;
    BOOL launched = run_capture(seed, cmd, log_path, 15000, &code, &timed_out, &err, &log_text);
    if (!launched) {
        w_appendf(&report, L"无法启动原生种子：%ls\r\nWindows error %lu\r\n", seed, (unsigned long)err);
    } else if (timed_out) {
        w_append(&report, L"原生编译超时（15 秒），已终止 xseed 子进程。\r\n");
    } else if (code != 0) {
        w_appendf(&report, L"编译失败 · xseed 退出码 %lu\r\n\r\n", (unsigned long)code);
        w_append_lines(&report, log_text);
    } else {
        w_append(&report, L"编译成功 · 自有原生 xseed x64 → Windows PE\r\n");
        w_append(&report, L"编译链未调用 Python、GCC、汇编器或链接器；生成物只导 KERNEL32。\r\n\r\n");
        w_append(&report, L"运行产物…\r\n");
        DWORD rcode = 0, rerr = 0;
        BOOL rtimeout = FALSE;
        WCHAR *runlog = NULL;
        WCHAR rcmd[32768];
        _snwprintf(rcmd, 32767, L"\"%ls\"", exe_path);
        rcmd[32767] = 0;
        BOOL run_launched = run_capture(exe_path, rcmd, log_path, 5000, &rcode, &rtimeout, &rerr, &runlog);
        if (!run_launched) {
            w_appendf(&report, L"无法启动生成的 PE：Windows error %lu\r\n", (unsigned long)rerr);
        } else if (rtimeout) {
            w_append(&report, L"运行超时（5 秒），已终止子进程。\r\n\r\n");
            w_append_lines(&report, runlog);
        } else {
            if (rcode == 0) w_append(&report, L"运行成功 · 进程退出码 0\r\n\r\n");
            else w_appendf(&report, L"运行结束 · 进程退出码 %lu\r\n\r\n", (unsigned long)rcode);
            w_append_lines(&report, runlog);
        }
        free(runlog);
    }
    SetWindowTextW(g_output, report.data);
    finish_report(report.data);
    free(log_text);
    free(report.data);
    DeleteFileW(src_path);
    DeleteFileW(log_path);
    /* Keep --output for callers; default cache output is ephemeral but kept
       until the next run so the user can inspect it. */
    g_busy = FALSE;
}

static BOOL is_primary_button(int id)
{
    return id == ID_RUN;
}

static const WCHAR *button_label(int id)
{
    switch (id) {
    case ID_RUN: return L"▶  运行 F5";
    case ID_OPEN: return L"打开";
    case ID_SAVE: return L"保存";
    case ID_SAVE_AS: return L"另存为";
    case ID_NEW: return L"新建";
    default: return L"";
    }
}

static void layout_controls(HWND hwnd)
{
    RECT rc;
    GetClientRect(hwnd, &rc);
    int cw = rc.right - rc.left;
    int ch = rc.bottom - rc.top;
    if (cw <= 0 || ch <= 0) return;
    static const struct { int id; int width; } defs[] = {
        {ID_RUN, 128}, {ID_OPEN, 88}, {ID_SAVE, 88}, {ID_SAVE_AS, 104}, {ID_NEW, 88}
    };
    int x = XN_PAD;
    for (size_t i = 0; i < sizeof(defs) / sizeof(defs[0]); ++i) {
        HWND b = GetDlgItem(hwnd, defs[i].id);
        if (b != NULL) MoveWindow(b, x, XN_BUTTON_Y, defs[i].width, XN_BUTTON_H, TRUE);
        x += defs[i].width + 10;
    }
    int body_w = cw - 2 * XN_PAD;
    int gap = 20;
    int source_w = ((body_w - gap) * 58) / 100;
    int output_w = body_w - gap - source_w;
    int body_h = ch - XN_BODY_Y - XN_PAD;
    if (body_h < 120) body_h = 120;
    if (g_source != NULL) MoveWindow(g_source, XN_PAD, XN_BODY_Y, source_w, body_h, TRUE);
    if (g_output != NULL) {
        MoveWindow(g_output, XN_PAD + source_w + gap, XN_BODY_Y, output_w, body_h, TRUE);
    }
}

static void paint_header(HWND hwnd, HDC dc)
{
    RECT rc;
    GetClientRect(hwnd, &rc);
    HBRUSH old = (HBRUSH)SelectObject(dc, g_logo_bg);
    HPEN none = CreatePen(PS_SOLID, 1, RGB(45, 212, 191));
    HPEN oldp = (HPEN)SelectObject(dc, none);
    RoundRect(dc, XN_PAD, 16, XN_PAD + 54, 70, 14, 14);
    SelectObject(dc, oldp);
    DeleteObject(none);
    SelectObject(dc, old);
    SetBkMode(dc, TRANSPARENT);
    SetTextColor(dc, RGB(255, 255, 255));
    HFONT oldf = (HFONT)SelectObject(dc, g_logo);
    RECT lr = {XN_PAD, 16, XN_PAD + 54, 70};
    DrawTextW(dc, L"X", -1, &lr, DT_CENTER | DT_VCENTER | DT_SINGLELINE);
    SelectObject(dc, oldf);
    SetTextColor(dc, RGB(241, 245, 249));
    oldf = (HFONT)SelectObject(dc, g_title);
    RECT tr = {XN_PAD + 70, 7, rc.right - 400, 52};
    DrawTextW(dc, L"X Studio", -1, &tr, DT_LEFT | DT_VCENTER | DT_SINGLELINE);
    SelectObject(dc, oldf);
    SetTextColor(dc, RGB(148, 163, 184));
    oldf = (HFONT)SelectObject(dc, g_ui);
    RECT sr = {XN_PAD + 72, 47, rc.right - 400, 74};
    DrawTextW(dc, L"原生预览  ·  C 种子界面  →  xseed 0.2.0  →  x64 PE", -1, &sr,
              DT_LEFT | DT_VCENTER | DT_SINGLELINE);
    SelectObject(dc, oldf);
    RECT br = {rc.right - 390, 26, rc.right - XN_PAD, 66};
    SetTextColor(dc, RGB(94, 234, 212));
    oldf = (HFONT)SelectObject(dc, g_ui_bold);
    DrawTextW(dc, L"Native Preview  ·  Win32", -1, &br,
              DT_RIGHT | DT_VCENTER | DT_SINGLELINE);
    SelectObject(dc, oldf);
    SetTextColor(dc, RGB(45, 212, 191));
    oldf = (HFONT)SelectObject(dc, g_ui_bold);
    RECT sl = {XN_PAD, 135, rc.right / 2, 161};
    DrawTextW(dc, L"X 源码  ·  当前缓冲区", -1, &sl,
              DT_LEFT | DT_VCENTER | DT_SINGLELINE);
    SelectObject(dc, oldf);
    SetTextColor(dc, RGB(251, 191, 36));
    oldf = (HFONT)SelectObject(dc, g_ui_bold);
    RECT ol = {rc.right / 2 + 60, 135, rc.right - XN_PAD, 161};
    DrawTextW(dc, L"输出与诊断", -1, &ol,
              DT_LEFT | DT_VCENTER | DT_SINGLELINE);
    SelectObject(dc, oldf);
}

static LRESULT CALLBACK wnd_proc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp)
{
    switch (msg) {
    case WM_CREATE: {
        g_main = hwnd;
        g_ui = CreateFontW(-18, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE,
                           DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                           CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_SWISS, L"Microsoft YaHei UI");
        g_ui_bold = CreateFontW(-18, 0, 0, 0, FW_SEMIBOLD, FALSE, FALSE, FALSE,
                                DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                                CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_SWISS, L"Microsoft YaHei UI");
        g_title = CreateFontW(-34, 0, 0, 0, FW_BOLD, FALSE, FALSE, FALSE,
                              DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                              CLEARTYPE_QUALITY, DEFAULT_PITCH | FF_SWISS, L"Segoe UI");
        g_logo = CreateFontW(-42, 0, 0, 0, FW_BOLD, FALSE, FALSE, FALSE,
                             DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                             CLEARTYPE_QUALITY, FIXED_PITCH | FF_MODERN, L"Consolas");
        g_editor = CreateFontW(-21, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE,
                               DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS,
                               CLEARTYPE_QUALITY, FIXED_PITCH | FF_MODERN, L"Consolas");
        g_bg = CreateSolidBrush(RGB(6, 15, 25));
        g_edit_bg = CreateSolidBrush(RGB(11, 22, 35));
        g_out_bg = CreateSolidBrush(RGB(9, 18, 29));
        g_logo_bg = CreateSolidBrush(RGB(13, 148, 136));
        g_button_bg = CreateSolidBrush(RGB(22, 41, 57));
        g_button_primary = CreateSolidBrush(RGB(45, 212, 191));
        g_button_border = CreatePen(PS_SOLID, 1, RGB(45, 70, 90));
        g_button_primary_border = CreatePen(PS_SOLID, 1, RGB(45, 212, 191));
        g_source = CreateWindowExW(0, L"EDIT", L"",
            WS_CHILD | WS_VISIBLE | WS_TABSTOP | WS_VSCROLL | WS_HSCROLL |
            ES_MULTILINE | ES_AUTOVSCROLL | ES_AUTOHSCROLL | ES_NOHIDESEL | ES_WANTRETURN,
            XN_PAD, XN_BODY_Y, 700, 600, hwnd, (HMENU)(INT_PTR)ID_SOURCE, g_inst, NULL);
        g_output = CreateWindowExW(0, L"EDIT", L"",
            WS_CHILD | WS_VISIBLE | WS_VSCROLL | ES_MULTILINE |
            ES_AUTOVSCROLL | ES_READONLY | ES_NOHIDESEL,
            XN_PAD + 724, XN_BODY_Y, 500, 600, hwnd, (HMENU)(INT_PTR)ID_OUTPUT, g_inst, NULL);
        if (g_source == NULL || g_output == NULL) return -1;
        SendMessageW(g_source, WM_SETFONT, (WPARAM)g_editor, TRUE);
        SendMessageW(g_output, WM_SETFONT, (WPARAM)g_editor, TRUE);
        SendMessageW(g_source, EM_SETLIMITTEXT, 0, 0);
        SendMessageW(g_source, EM_SETMARGINS, EC_LEFTMARGIN | EC_RIGHTMARGIN,
                     MAKELPARAM(12, 12));
        SendMessageW(g_output, EM_SETMARGINS, EC_LEFTMARGIN | EC_RIGHTMARGIN,
                     MAKELPARAM(12, 12));
        static const int ids[] = {ID_RUN, ID_OPEN, ID_SAVE, ID_SAVE_AS, ID_NEW};
        for (size_t i = 0; i < sizeof(ids) / sizeof(ids[0]); ++i) {
            HWND b = CreateWindowExW(0, L"BUTTON", button_label(ids[i]),
                WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_OWNERDRAW,
                0, XN_BUTTON_Y, 88, XN_BUTTON_H, hwnd,
                (HMENU)(INT_PTR)ids[i], g_inst, NULL);
            if (b != NULL) SendMessageW(b, WM_SETFONT, (WPARAM)g_ui_bold, TRUE);
        }
        /* Dark scrollbars and title bar when the current OS supports them. */
        BOOL dark = TRUE;
        typedef HRESULT (WINAPI *DwmSetWindowAttributeFn)(HWND, DWORD, LPCVOID, DWORD);
        typedef HRESULT (WINAPI *SetWindowThemeFn)(HWND, LPCWSTR, LPCWSTR);
        HMODULE dwm = LoadLibraryW(L"dwmapi.dll");
        if (dwm != NULL) {
            DwmSetWindowAttributeFn setter =
                (DwmSetWindowAttributeFn)(void *)GetProcAddress(dwm, "DwmSetWindowAttribute");
            if (setter != NULL) {
                setter(hwnd, 20, &dark, sizeof(dark));
                setter(hwnd, 19, &dark, sizeof(dark));
            }
            FreeLibrary(dwm);
        }
        HMODULE ux = LoadLibraryW(L"uxtheme.dll");
        if (ux != NULL) {
            SetWindowThemeFn theme =
                (SetWindowThemeFn)(void *)GetProcAddress(ux, "SetWindowTheme");
            if (theme != NULL) {
                theme(g_source, L"DarkMode_Explorer", NULL);
                theme(g_output, L"DarkMode_Explorer", NULL);
            }
            FreeLibrary(ux);
        }
        g_auto_run = g_auto_run ? TRUE : FALSE;
        if (g_open_path[0] != 0) {
            if (!load_path_into_editor(g_open_path)) {
                set_source_text(g_default_source, TRUE);
                g_path[0] = 0;
                update_title();
            }
        } else {
            set_source_text(g_default_source, TRUE);
            set_output_text(L"就绪 · 按 F5 由独立 xseed 原生编译并运行。\r\n这是限域原生路径预览：尚无 dif、浮点、loint、字符串变量、list、C/Python 或完整 UI。");
        }
        layout_controls(hwnd);
        RegisterHotKey(hwnd, 1, MOD_NOREPEAT, VK_F5);
        RegisterHotKey(hwnd, 2, MOD_CONTROL | MOD_NOREPEAT, 'O');
        RegisterHotKey(hwnd, 3, MOD_CONTROL | MOD_NOREPEAT, 'S');
        RegisterHotKey(hwnd, 4, MOD_CONTROL | MOD_NOREPEAT, 'N');
        return 0;
    }
    case WM_SIZE:
        layout_controls(hwnd);
        InvalidateRect(hwnd, NULL, TRUE);
        return 0;
    case WM_ERASEBKGND: {
        RECT rc;
        GetClientRect(hwnd, &rc);
        FillRect((HDC)wp, &rc, g_bg);
        return 1;
    }
    case WM_PAINT: {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(hwnd, &ps);
        paint_header(hwnd, dc);
        EndPaint(hwnd, &ps);
        return 0;
    }
    case WM_CTLCOLOREDIT:
    case WM_CTLCOLORSTATIC: {
        HDC dc = (HDC)wp;
        HWND ctl = (HWND)lp;
        if (ctl == g_source) {
            SetTextColor(dc, RGB(226, 236, 246));
            SetBkColor(dc, RGB(11, 22, 35));
            return (LRESULT)g_edit_bg;
        }
        if (ctl == g_output) {
            SetTextColor(dc, RGB(203, 218, 232));
            SetBkColor(dc, RGB(9, 18, 29));
            return (LRESULT)g_out_bg;
        }
        SetBkColor(dc, RGB(6, 15, 25));
        return (LRESULT)g_bg;
    }
    case WM_DRAWITEM: {
        DRAWITEMSTRUCT *dis = (DRAWITEMSTRUCT *)lp;
        int id = (int)dis->CtlID;
        if (id < ID_RUN || id > ID_NEW) break;
        BOOL primary = is_primary_button(id);
        BOOL pressed = (dis->itemState & ODS_SELECTED) != 0;
        HBRUSH brush = primary ? g_button_primary : g_button_bg;
        HPEN pen = primary ? g_button_primary_border : g_button_border;
        HGDIOBJ oldb = SelectObject(dis->hDC, brush);
        HGDIOBJ oldp = SelectObject(dis->hDC, pen);
        RoundRect(dis->hDC, 0, 0, dis->rcItem.right, dis->rcItem.bottom, 12, 12);
        SelectObject(dis->hDC, oldp);
        SelectObject(dis->hDC, oldb);
        if (!pressed) {
            /* Keep the full label crisp; owner-drawn buttons do not inherit
               the static foreground color from WM_CTLCOLORBTN. */
        }
        SetBkMode(dis->hDC, TRANSPARENT);
        SetTextColor(dis->hDC, primary ? RGB(4, 31, 36) : RGB(214, 228, 241));
        HFONT oldf = (HFONT)SelectObject(dis->hDC, g_ui_bold);
        RECT tr = dis->rcItem;
        if (pressed) OffsetRect(&tr, 0, 1);
        DrawTextW(dis->hDC, button_label(id), -1, &tr,
                  DT_CENTER | DT_VCENTER | DT_SINGLELINE);
        SelectObject(dis->hDC, oldf);
        if (dis->itemState & ODS_FOCUS) {
            RECT fr = dis->rcItem;
            InflateRect(&fr, -4, -4);
            DrawFocusRect(dis->hDC, &fr);
        }
        return TRUE;
    }
    case WM_COMMAND: {
        int id = LOWORD(wp);
        if ((HWND)lp == g_source && HIWORD(wp) == EN_CHANGE) {
            if (!g_suppress_change && !g_dirty) {
                g_dirty = TRUE;
                update_title();
            }
            return 0;
        }
        switch (id) {
        case ID_RUN: command_run(); return 0;
        case ID_OPEN: command_open(); return 0;
        case ID_SAVE: command_save(); return 0;
        case ID_SAVE_AS: command_save_as(); return 0;
        case ID_NEW: command_new(); return 0;
        default: return 0;
        }
    }
    case WM_HOTKEY:
        if (wp == 1) command_run();
        else if (wp == 2) command_open();
        else if (wp == 3) command_save();
        else if (wp == 4) command_new();
        return 0;
    case WM_CLOSE:
        if (maybe_discard()) DestroyWindow(hwnd);
        return 0;
    case WM_DESTROY:
        UnregisterHotKey(hwnd, 1);
        UnregisterHotKey(hwnd, 2);
        UnregisterHotKey(hwnd, 3);
        UnregisterHotKey(hwnd, 4);
        if (g_ui) DeleteObject(g_ui);
        if (g_ui_bold) DeleteObject(g_ui_bold);
        if (g_title) DeleteObject(g_title);
        if (g_logo) DeleteObject(g_logo);
        if (g_editor) DeleteObject(g_editor);
        if (g_bg) DeleteObject(g_bg);
        if (g_edit_bg) DeleteObject(g_edit_bg);
        if (g_out_bg) DeleteObject(g_out_bg);
        if (g_logo_bg) DeleteObject(g_logo_bg);
        if (g_button_bg) DeleteObject(g_button_bg);
        if (g_button_primary) DeleteObject(g_button_primary);
        if (g_button_border) DeleteObject(g_button_border);
        if (g_button_primary_border) DeleteObject(g_button_primary_border);
        PostQuitMessage(0);
        return 0;
    }
    return DefWindowProcW(hwnd, msg, wp, lp);
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, PWSTR command, int show)
{
    (void)prev;
    (void)command;
    g_inst = inst;
    int argc = 0;
    WCHAR **argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    if (argv != NULL) {
        for (int i = 1; i < argc; ++i) {
            if (wcscmp(argv[i], L"--open") == 0 && i + 1 < argc) {
                copy_w(g_open_path, 32768, argv[++i]);
            } else if (wcscmp(argv[i], L"--output") == 0 && i + 1 < argc) {
                copy_w(g_output_path, 32768, argv[++i]);
            } else if (wcscmp(argv[i], L"--report") == 0 && i + 1 < argc) {
                copy_w(g_report_path, 32768, argv[++i]);
            } else if (wcscmp(argv[i], L"--auto-run") == 0) {
                g_auto_run = TRUE;
            }
        }
        LocalFree(argv);
    }
    WNDCLASSEXW wc;
    ZeroMemory(&wc, sizeof(wc));
    wc.cbSize = sizeof(wc);
    wc.style = CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc = wnd_proc;
    wc.hInstance = inst;
    wc.hCursor = LoadCursorW(NULL, IDC_ARROW);
    wc.hIcon = LoadIconW(inst, MAKEINTRESOURCEW(1));
    if (wc.hIcon == NULL) wc.hIcon = LoadIconW(NULL, IDI_APPLICATION);
    wc.hIconSm = (HICON)LoadImageW(inst, MAKEINTRESOURCEW(1), IMAGE_ICON,
                                   0, 0, LR_DEFAULTSIZE | LR_SHARED);
    wc.hbrBackground = NULL;
    wc.lpszClassName = XN_CLASS;
    if (!RegisterClassExW(&wc)) return 1;
    int sw = GetSystemMetrics(SM_CXSCREEN);
    int sh = GetSystemMetrics(SM_CYSCREEN);
    int ww = XN_WIDTH, wh = XN_HEIGHT;
    if (ww > sw - 60) ww = sw - 60;
    if (wh > sh - 80) wh = sh - 80;
    HWND hwnd = CreateWindowExW(0, XN_CLASS, XN_TITLE,
        WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN,
        (sw - ww) / 2, (sh - wh) / 2, ww, wh, NULL, NULL, inst, NULL);
    if (hwnd == NULL) return 2;
    ShowWindow(hwnd, show ? show : SW_SHOWNORMAL);
    UpdateWindow(hwnd);
    if (g_auto_run) PostMessageW(hwnd, WM_COMMAND, (WPARAM)ID_RUN, 0);
    MSG msg;
    while (GetMessageW(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return (int)msg.wParam;
}
