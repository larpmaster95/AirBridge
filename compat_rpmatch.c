#define _DEFAULT_SOURCE 1
#define _DARWIN_C_SOURCE 1
#include <langinfo.h>
#include <regex.h>
#include <stddef.h>
#include "compat_rpmatch.h"

/* Locale response classification. The caller must not concurrently change
 * the global locale. Unlike the native interface, NULL is rejected safely.
 * This implementation is local to the application. */
static int matches(const char *response, nl_item item) {
    const char *expression = nl_langinfo(item);
    regex_t pattern;
    if (!expression || !*expression) return -1;
    if (regcomp(&pattern, expression, REG_EXTENDED | REG_NOSUB) != 0)
        return -1;
    int rc = regexec(&pattern, response, 0, NULL, 0);
    regfree(&pattern);
    return rc == 0 ? 1 : rc == REG_NOMATCH ? 0 : -1;
}
int ab_rpmatch(const char *response) {
    if (!response) return -1;
    int yes = matches(response, YESEXPR);
    if (yes != 0) return yes;
    int no = matches(response, NOEXPR);
    return no == 1 ? 0 : -1;
}
