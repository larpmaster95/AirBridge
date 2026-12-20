#pragma once
#import <Foundation/Foundation.h>

#ifdef __cplusplus
extern "C" {
#endif
// Main-thread only. These traits are scoped to the caller's drawing code.
void ABWithAppearance(BOOL dark, BOOL elevated, void (^body)(BOOL,BOOL));
BOOL ABCheckAppearance(void);
#ifdef __cplusplus
}
#endif
