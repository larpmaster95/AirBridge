/* Nonprivileged local-only public interfaces; no daemon, network, or system files.
   This proves baseline behavior, not the missing private kernel ABI. */
#define _DEFAULT_SOURCE
#define _DARWIN_C_SOURCE
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <spawn.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/utsname.h>
#include <time.h>
#include <unistd.h>

static unsigned tests,failures;
static void check(const char *name,int ok) {
    ++tests;if(!ok) ++failures;
    printf("%s %s\n",name,ok?"PASS":"FAIL");
}
static void memory_test(void) {
    long page=sysconf(_SC_PAGESIZE);
    printf("PAGE_SIZE %ld\n",page);
    check("PAGE_SIZE_VALID",page>0 && page<=1024*1024 && (page&(page-1))==0);
    if(page<=0||page>1024*1024) return;
    size_t n=(size_t)page;
    unsigned char *mem=mmap(NULL,n*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON,-1,0);
    check("VM_MAP",mem!=MAP_FAILED);
    if(mem==MAP_FAILED) return;
    check("VM_ZEROED",mem[0]==0 && mem[n]==0);
    mem[0]=17;mem[n]=29;mem[2*n-1]=41;
    check("VM_READ_WRITE",mem[0]==17 && mem[n]==29 && mem[2*n-1]==41);
    int rc=mprotect(mem+n,n,PROT_READ);
    check("VM_READ_ONLY",rc==0);
    check("VM_READ_ONLY_CONTENT",mem[n]==29 && mem[2*n-1]==41);
    rc=mprotect(mem+n,n,PROT_READ|PROT_WRITE);
    check("VM_RESTORE_WRITE",rc==0);
    if(rc==0) {mem[n]=51;check("VM_RESTORED_CONTENT",mem[0]==17 && mem[n]==51);}
    check("VM_UNMAP",munmap(mem,n*2)==0);
}
static void pipe_test(void) {
    int f[2];
    int rc=pipe(f);
    check("PIPE_CREATE",rc==0);
    if(rc) return;
    int flags=fcntl(f[0],F_GETFL);
    int nonblock=flags>=0 && fcntl(f[0],F_SETFL,flags|O_NONBLOCK)==0;
    check("PIPE_SET_NONBLOCK",nonblock);
    if(!nonblock) {close(f[0]);close(f[1]);return;}
    char c=0;errno=0;
    ssize_t got=read(f[0],&c,1);
    check("PIPE_EMPTY",got==-1 && (errno==EAGAIN || errno==EWOULDBLOCK));
    struct pollfd p={.fd=f[0],.events=POLLIN};
    check("PIPE_POLL_EMPTY",poll(&p,1,0)==0);
    check("PIPE_WRITE",write(f[1],"X",1)==1);
    check("PIPE_POLL_READY",poll(&p,1,1000)==1 && (p.revents&POLLIN));
    check("PIPE_READ",read(f[0],&c,1)==1 && c=='X');
    check("PIPE_CLOSE_WRITE",close(f[1])==0);
    check("PIPE_EOF",read(f[0],&c,1)==0);
    check("PIPE_CLOSE_READ",close(f[0])==0);
}
static void socket_test(void) {
    int f[2];int rc=socketpair(AF_UNIX,SOCK_DGRAM,0,f);
    check("LOCAL_SOCKET_PAIR",rc==0);
    if(rc) return;
    int flags=fcntl(f[1],F_GETFL);
    int nonblock=flags>=0 && fcntl(f[1],F_SETFL,flags|O_NONBLOCK)==0;
    check("LOCAL_SOCKET_NONBLOCK",nonblock);
    if(nonblock) {
        char buf[8]={0};
        check("LOCAL_SOCKET_SEND",send(f[0],"AB",2,0)==2);
        struct pollfd p={.fd=f[1],.events=POLLIN};
        check("LOCAL_SOCKET_READY",poll(&p,1,1000)==1 && (p.revents&POLLIN));
        check("LOCAL_SOCKET_RECEIVE",recv(f[1],buf,sizeof buf,0)==2 && memcmp(buf,"AB",2)==0);
    }
    int a=close(f[0]),b=close(f[1]);
    check("LOCAL_SOCKET_CLOSE",a==0 && b==0);
}
static void *worker(void *p) { return p; }
static void thread_test(void) {
    pthread_t t;int token=42;void *result=NULL;
    int rc=pthread_create(&t,NULL,worker,&token);
    check("THREAD_CREATE",rc==0);
    if(rc) return;
    rc=pthread_join(t,&result);
    check("THREAD_JOIN",rc==0);
    check("THREAD_RESULT",result==&token);
}
static void spawn_test(void) {
    posix_spawnattr_t attr;
    int rc=posix_spawnattr_init(&attr);
    check("SPAWN_ATTR_INIT",rc==0);
    if(!rc) {
        short flags=-1;
        check("SPAWN_ATTR_FLAGS",posix_spawnattr_getflags(&attr,&flags)==0);
        check("SPAWN_ATTR_SET_ZERO",posix_spawnattr_setflags(&attr,0)==0);
        flags=-1;check("SPAWN_ATTR_GET_ZERO",posix_spawnattr_getflags(&attr,&flags)==0 && flags==0);
        check("SPAWN_ATTR_DESTROY",posix_spawnattr_destroy(&attr)==0);
    }
    /* No process is actually launched, and no identity is altered. */
    posix_spawn_file_actions_t actions;
    rc=posix_spawn_file_actions_init(&actions);
    check("SPAWN_ACTIONS_INIT",rc==0);
    if(!rc) check("SPAWN_ACTIONS_DESTROY",posix_spawn_file_actions_destroy(&actions)==0);
}
int main(void) {
    setvbuf(stdout,NULL,_IONBF,0);
    struct utsname u;
    if(uname(&u)==0) printf("AirBridge R8 baseline %s %s %s\n",u.sysname,u.release,u.machine);
#ifdef __ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__
    printf("COMPILED_MIN_IOS %d\n",__ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__);
#endif
    memory_test();pipe_test();socket_test();thread_test();spawn_test();
    struct timespec a={0},b={0};
    int r1=clock_gettime(CLOCK_MONOTONIC,&a),r2=clock_gettime(CLOCK_MONOTONIC,&b);
    check("CLOCK_MONOTONIC",r1==0 && r2==0 && a.tv_nsec>=0 && a.tv_nsec<1000000000L &&
          (b.tv_sec>a.tv_sec || (b.tv_sec==a.tv_sec && b.tv_nsec>=a.tv_nsec)));
    printf("RESULT %s tests=%u failures=%u\n",failures?"FAIL":"PASS",tests,failures);
    return failures?1:0;
}
