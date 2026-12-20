#include "Port.h"
#include "HTMLEntitySearch.h"
#include "HTMLEntityTable.h"
#include <string.h>
using namespace WebCore;

int ab13_entity(const char *name,size_t n,uint32_t out[2]){
    if(!name||!n||n>64||!out)return 0;
    HTMLEntitySearch search;
    for(size_t i=0;i<n;i++){
        if((unsigned char)name[i]>127||!name[i])return 0;
        search.advance((UChar)name[i]);
        if(!search.isEntityPrefix())return 0;
    }
    auto *match=search.mostRecentMatch();
    if(!match||match->length!=(int)n||memcmp(match->entity,name,n))return 0;
    out[0]=match->firstValue;out[1]=match->secondValue;
    return out[1]?2:1;
}
unsigned ab13_verify_table(void) {
    unsigned good=0;uint32_t pair[2]={};
    for(auto *e=HTMLEntityTable::firstEntry();e<=HTMLEntityTable::lastEntry();++e){
        int n=ab13_entity((const char*)e->entity,e->length,pair);
        if(n==(e->secondValue?2:1)&&pair[0]==(uint32_t)e->firstValue&&pair[1]==(uint32_t)e->secondValue)++good;
    }
    if(ab13_entity("amp;X",5,pair)||ab13_entity("a\0p;",4,pair)||ab13_entity(nullptr,0,pair))return 0;
    return good;
}
