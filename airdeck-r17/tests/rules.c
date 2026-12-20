#include "../src/Rules.h"
#include <assert.h>
int main(void) {
    for(unsigned long n=0;n<17;n++) {
        assert(rowsFor(n,0)==n);
        assert(rowsFor(n,1)==n+(n>=3&&n<=6));
    }
    assert(fraction(2)==1 && fraction(-1)==0 && fraction(.3)==.3);
    assert(fraction(NAN)==0 && fraction(INFINITY)==0);
    return 0;
}
