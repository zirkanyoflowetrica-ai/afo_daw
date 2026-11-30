#define UNICODE
#define _UNICODE
#include <windows.h>
#include <string>

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR args, int) {
    wchar_t filename[32768];
    GetModuleFileNameW(nullptr, filename, 32768);
    std::wstring full(filename), root=full.substr(0,full.find_last_of(L"\\/"));
    std::wstring name=full.substr(full.find_last_of(L"\\/")+1);
    bool hub=name==L"AFHub.exe", afo=name==L"AllForOne.exe";
    std::wstring target=root+(afo?L"\\EXE\\AllForOne.exe":L"\\Programs\\AFRuntime-0.2.1\\AFEcosystem.exe");
    if(GetFileAttributesW(target.c_str())==INVALID_FILE_ATTRIBUTES) {
        MessageBoxW(nullptr,L"Faltan archivos del programa. Repara la instalación desde AF Hub.",L"AllForOne",MB_ICONERROR); return 2;
    }
    SetEnvironmentVariableW(L"AF_ROOT", root.c_str());
    std::wstring cmd=L"\""+target+L"\" "+(afo?L"":hub?L"--hub ":L"--training ")+args;
    STARTUPINFOW si{}; si.cb=sizeof(si); PROCESS_INFORMATION pi{};
    if(!CreateProcessW(target.c_str(),cmd.data(),nullptr,nullptr,FALSE,CREATE_NO_WINDOW,nullptr,root.c_str(),&si,&pi)) {
        MessageBoxW(nullptr,L"No se pudo abrir el programa. Revisa los archivos instalados.",L"AllForOne",MB_ICONERROR);return 3;
    }
    CloseHandle(pi.hThread); WaitForSingleObject(pi.hProcess,INFINITE); DWORD result=0; GetExitCodeProcess(pi.hProcess,&result);CloseHandle(pi.hProcess);return static_cast<int>(result);
}
