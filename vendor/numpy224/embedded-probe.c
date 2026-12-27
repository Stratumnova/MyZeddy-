#include <Python.h>
#include <stdio.h>
int main(int argc,char**argv){
 if(argc!=5)return 2;
 PyConfig c;PyConfig_InitIsolatedConfig(&c);c.site_import=0;c.write_bytecode=0;c.parse_argv=0;
 c.module_search_paths_set=1;
 for(int i=1;i<=3;i++){wchar_t *w=Py_DecodeLocale(argv[i],NULL);if(!w)return 3;PyStatus s=PyWideStringList_Append(&c.module_search_paths,w);PyMem_RawFree(w);if(PyStatus_Exception(s))Py_ExitStatusException(s);}
 PyStatus s=PyConfig_SetBytesString(&c,&c.program_name,argv[0]);if(PyStatus_Exception(s))Py_ExitStatusException(s);
 s=Py_InitializeFromConfig(&c);PyConfig_Clear(&c);if(PyStatus_Exception(s))Py_ExitStatusException(s);
 FILE *f=fopen(argv[4],"r");if(!f){perror("probe script");return 4;}
 int rc=PyRun_SimpleFileEx(f,argv[4],1);if(Py_FinalizeEx()<0)rc=1;return rc!=0;
}
