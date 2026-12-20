#include "Port.h"
#include <iconv.h>
#include <string.h>
#include <errno.h>
/* All encodings below are explicit. No filesystem locale lookups. */
const char *ab13_locale_charset(void){return "UTF-8";}
const char *ab13_encoding(unsigned n){
    static const char *names[]={"UTF-8","WINDOWS-1256","ISO-8859-1","SHIFT_JIS","BIG5","UTF-16LE"};
    return n<sizeof(names)/sizeof(*names)?names[n]:NULL;
}
int ab13_convert(unsigned codec,int to_utf8,const void *input,size_t count,void *output,size_t cap,size_t *produced){
    if(produced)*produced=0;
    if(!input||!output||!produced||!ab13_encoding(codec)||count>1024*1024||cap>4*1024*1024)return EINVAL;
    const char *legacy=ab13_encoding(codec),*utf="UTF-8";
    iconv_t cd=iconv_open(to_utf8?utf:legacy,to_utf8?legacy:utf);
    if(cd==(iconv_t)-1)return errno?errno:EINVAL;
    char *in=(char*)input,*out=(char*)output;size_t remain=cap;
    size_t result=iconv(cd,&in,&count,&out,&remain);
    int err=result==(size_t)-1?errno:result||count?EILSEQ:0;
    if(!err&&iconv(cd,NULL,NULL,&out,&remain)==(size_t)-1)err=errno;
    iconv_close(cd);if(!err)*produced=cap-remain;
    return err;
}
unsigned ab13_verify_codecs(void){
    const char *vectors[]={"Air 1 ✓","مرحبا","café","日本語","中文","iPad 🌐"};
    unsigned good=0;char temp[128],result[128];size_t x=0,y=0;
    for(unsigned k=0;k<6;k++){
        size_t bytes=strlen(vectors[k]);
        if(!ab13_convert(k,0,vectors[k],bytes,temp,sizeof temp,&x)&&
           !ab13_convert(k,1,temp,x,result,sizeof result,&y)&&bytes==y&&!memcmp(result,vectors[k],y))++good;
    }
    if(ab13_convert(99,1,"x",1,temp,128,&x)!=EINVAL||x)return 0;
    if(ab13_convert(0,1,"abc",3,temp,1,&x)!=E2BIG||x)return 0;
    if(!ab13_convert(5,1,"A",1,temp,128,&x)||x)return 0;
    return good;
}
