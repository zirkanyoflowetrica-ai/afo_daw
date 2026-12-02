#define UNICODE
#define _UNICODE
#include <windows.h>
#include <string>
int WINAPI wWinMain(HINSTANCE,HINSTANCE,PWSTR args,int){
    wchar_t buffer[32768];GetModuleFileNameW(nullptr,buffer,32768);std::wstring full(buffer),root=full.substr(0,full.find_last_of(L"\\/"));
    std::wstring target=root+L"\\Programs\\AFHub-0.5.1\\AFHubApp.exe";
    if(GetFileAttributesW(target.c_str())==INVALID_FILE_ATTRIBUTES){MessageBoxW(nullptr,L"Faltan archivos de AF Hub. Ejecuta de nuevo su instalador para reparar el launcher.",L"AF Hub",MB_ICONERROR);return 2;}
    SetEnvironmentVariableW(L"AF_ROOT",root.c_str());std::wstring cmd=L"\""+target+L"\" "+args;
    STARTUPINFOW si{};si.cb=sizeof(si);PROCESS_INFORMATION pi{};
    if(!CreateProcessW(target.c_str(),cmd.data(),nullptr,nullptr,FALSE,CREATE_NO_WINDOW,nullptr,root.c_str(),&si,&pi))return 3;
    CloseHandle(pi.hThread);WaitForSingleObject(pi.hProcess,INFINITE);DWORD code=1;GetExitCodeProcess(pi.hProcess,&code);CloseHandle(pi.hProcess);return int(code);
}
