#define UNICODE
#define _UNICODE
#include <windows.h>
#include <string>
int WINAPI wWinMain(HINSTANCE,HINSTANCE,PWSTR args,int){
    wchar_t buffer[32768];GetModuleFileNameW(nullptr,buffer,32768);std::wstring full(buffer),root=full.substr(0,full.find_last_of(L"\\/"));
    bool hub=full.substr(full.find_last_of(L"\\/")+1)==L"AFHub.exe";
    std::wstring target=root+L"\\Programs\\Cantoria-0.3.0\\CantoriaApp.exe";
    if(GetFileAttributesW(target.c_str())==INVALID_FILE_ATTRIBUTES){MessageBoxW(nullptr,L"Falta la aplicación. Reinstala Cantoria conservando tus datos.",L"Cantoria",MB_ICONERROR);return 2;}
    SetEnvironmentVariableW(L"AF_ROOT",root.c_str());std::wstring command=L"\""+target+L"\" "+(hub?L"--hub ":L"")+args;
    STARTUPINFOW si{};si.cb=sizeof(si);PROCESS_INFORMATION info{};
    if(!CreateProcessW(target.c_str(),command.data(),nullptr,nullptr,FALSE,CREATE_NO_WINDOW,nullptr,root.c_str(),&si,&info))return 3;
    CloseHandle(info.hThread);WaitForSingleObject(info.hProcess,INFINITE);DWORD code=1;GetExitCodeProcess(info.hProcess,&code);CloseHandle(info.hProcess);return int(code);
}
