#include "Port.h"
#include <stdio.h>
#include <string.h>
int main(int argc,char **argv){
    unsigned a=ab13_verify_table(),b=ab13_verify_codecs();
    printf("WebCore %u/2231  iconv %u/6\n",a,b);
    if(a!=2231||b!=6)return 1;
    if(argc==2 && !strcmp(argv[1],"--list")){
        const char *encoding;
        for(unsigned i=0;(encoding=ab13_encoding(i));i++)puts(encoding);
    }
    if(argc==2 && !strcmp(argv[1],"--dump")){
        /* External harness compares the results against the original table. */
        char s[128];
        while(fgets(s,sizeof s,stdin)){
            uint32_t p[2]={0};size_t n=strcspn(s,"\r\n");
            int count=ab13_entity(s,n,p);
            printf("%.*s %d %u %u\n",(int)n,s,count,p[0],p[1]);
        }
    }
    return 0;
}
