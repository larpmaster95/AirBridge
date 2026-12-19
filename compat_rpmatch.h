#ifndef AB_COMPAT_RPMATCH_H
#define AB_COMPAT_RPMATCH_H
/* On the original iOS test executable only, provide the ABI spelling.
 * Host comparison deliberately uses a separate name. */
#if defined(__APPLE__) && defined(AB_EXPORT_RPMATCH)
int ab_rpmatch(const char *response) __asm("_rpmatch");
#else
int ab_rpmatch(const char *response);
#endif
#endif
