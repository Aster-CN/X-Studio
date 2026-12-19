// X Studio temporary native launcher (borrowed host boundary).
// It only starts the local Python/Tk workbench; it is not an X compiler.
// tools/xstudio.rc embeds the X icon; both this launcher and the Python GUI
// declare the same Windows AppUserModelID so the taskbar uses X Studio's mark.
#include <windows.h>
#include <cstring>
#include <string>
#include <vector>

namespace {

std::wstring quote(const std::wstring& value) {
    return L"\"" + value + L"\"";
}

bool exists(const std::wstring& path) {
    const DWORD attrs = GetFileAttributesW(path.c_str());
    return attrs != INVALID_FILE_ATTRIBUTES && !(attrs & FILE_ATTRIBUTE_DIRECTORY);
}

using SetAppIdFunction = HRESULT (WINAPI *)(LPCWSTR);

void claim_taskbar_identity() {
    HMODULE shell32 = LoadLibraryW(L"shell32.dll");
    if (!shell32) return;
    const FARPROC symbol = GetProcAddress(
        shell32, "SetCurrentProcessExplicitAppUserModelID");
    SetAppIdFunction set_app_id = nullptr;
    static_assert(sizeof(set_app_id) == sizeof(symbol));
    std::memcpy(&set_app_id, &symbol, sizeof(symbol));
    if (set_app_id) set_app_id(L"Aster.XStudio");
    FreeLibrary(shell32);
}

}  // namespace

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR arguments, int) {
    claim_taskbar_identity();
    wchar_t module[MAX_PATH * 4]{};
    const DWORD length = GetModuleFileNameW(nullptr, module, static_cast<DWORD>(std::size(module)));
    if (length == 0 || length >= std::size(module) - 1) {
        MessageBoxW(nullptr, L"Cannot locate the X Studio launcher.", L"X Studio", MB_ICONERROR);
        return 1;
    }
    std::wstring launcher(module, length);
    const std::size_t slash = launcher.find_last_of(L"\\/");
    const std::wstring bin = slash == std::wstring::npos ? L"." : launcher.substr(0, slash);
    const std::wstring root = bin + L"\\..";

    wchar_t* env_value = nullptr;
    std::size_t env_length = 0;
    _wdupenv_s(&env_value, &env_length, L"X_PYTHONW");
    std::wstring python = env_value && *env_value
        ? env_value
        : L"D:\\Dev\\Python\\pythonw.exe";
    if (env_value) free(env_value);
    if (!exists(python)) {
        python = L"pythonw.exe";
    }
    const std::wstring command =
        quote(python) + L" -B -X utf8 -m xlang.gui " + (arguments ? arguments : L"");
    // CreateProcessW takes the application separately and may modify its
    // command-line buffer, so give it a private mutable copy.
    std::vector<wchar_t> mutable_command(command.begin(), command.end());
    mutable_command.push_back(L'\0');

    STARTUPINFOW startup{};
    startup.cb = sizeof(startup);
    PROCESS_INFORMATION process{};
    if (!CreateProcessW(
            python.c_str(), mutable_command.data(), nullptr, nullptr, FALSE,
            CREATE_UNICODE_ENVIRONMENT, nullptr, root.c_str(), &startup, &process)) {
        const DWORD error = GetLastError();
        const std::wstring message =
            L"Cannot start X Studio with " + python +
            L"\nWindows error: " + std::to_wstring(error);
        MessageBoxW(nullptr, message.c_str(), L"X Studio", MB_ICONERROR);
        return 1;
    }
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    return 0;
}
