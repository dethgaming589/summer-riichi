// With Xcode the real headers are used; elsewhere, just the parts this app needs.
#if __has_include(<UIKit/UIKit.h>)
#import <UIKit/UIKit.h>
#import <WebKit/WebKit.h>
#else
#define nil ((id)0)
#define NULL ((void *)0)
#define YES ((BOOL)1)
#define NO ((BOOL)0)
typedef _Bool BOOL;
typedef unsigned long NSUInteger;
typedef long NSInteger;
typedef double CGFloat;
typedef struct { CGFloat x, y; } CGPoint;
typedef struct { CGFloat width, height; } CGSize;
typedef struct { CGPoint origin; CGSize size; } CGRect;
typedef struct { NSUInteger location, length; } NSRange;
@class NSString, NSError;

@protocol NSObject
- (NSString *)description;
@end
__attribute__((objc_root_class)) @interface NSObject <NSObject>
+ (instancetype)alloc;
- (instancetype)init;
@end
@protocol NSCopying
@end
@interface NSNumber : NSObject
@end
@interface NSString : NSObject <NSCopying>
@property(readonly) NSUInteger length;
@property(readonly, copy) NSString *pathExtension;
- (NSString *)stringByAppendingPathComponent:(NSString *)part;
- (NSString *)stringByAppendingString:(NSString *)part;
- (NSRange)rangeOfString:(NSString *)part;
- (BOOL)isEqualToString:(NSString *)other;
+ (instancetype)stringWithFormat:(NSString *)format, ...;
@end
@interface NSDictionary : NSObject
+ (instancetype)dictionaryWithObjects:(const id[])objects forKeys:(const id<NSCopying>[])keys count:(NSUInteger)count;
- (id)objectForKeyedSubscript:(id)key;
@end
@interface NSData : NSObject
@property(readonly) NSUInteger length;
+ (instancetype)data;
+ (instancetype)dataWithContentsOfFile:(NSString *)path options:(NSUInteger)options error:(NSError **)error;
@end
@interface NSBundle : NSObject
@property(class, readonly, strong) NSBundle *mainBundle;
@property(readonly, copy) NSString *resourcePath;
@end
@interface NSURL : NSObject
@property(readonly, copy) NSString *path;
+ (instancetype)URLWithString:(NSString *)text;
@end
@interface NSURLRequest : NSObject
@property(readonly, copy) NSURL *URL;
+ (instancetype)requestWithURL:(NSURL *)url;
@end
@interface NSURLResponse : NSObject
@end
@interface NSHTTPURLResponse : NSURLResponse
- (instancetype)initWithURL:(NSURL *)url statusCode:(NSInteger)code HTTPVersion:(NSString *)version headerFields:(NSDictionary *)fields;
@end

@interface UIColor : NSObject
+ (UIColor *)colorWithRed:(CGFloat)r green:(CGFloat)g blue:(CGFloat)b alpha:(CGFloat)a;
@end
@interface UIScreen : NSObject
@property(class, readonly, strong) UIScreen *mainScreen;
@property(readonly) CGRect bounds;
@end
@interface UIResponder : NSObject
@end
@interface UIApplication : UIResponder
@property(nonatomic, getter=isIdleTimerDisabled) BOOL idleTimerDisabled;
@end
@protocol UIApplicationDelegate <NSObject>
@end
@interface UIView : UIResponder
@property(nonatomic, copy) UIColor *backgroundColor;
@property(nonatomic, getter=isOpaque) BOOL opaque;
- (instancetype)initWithFrame:(CGRect)frame;
@end
@interface UIScrollView : UIView
@property(nonatomic, getter=isScrollEnabled) BOOL scrollEnabled;
@property(nonatomic) BOOL bounces;
@property(nonatomic) NSInteger contentInsetAdjustmentBehavior;
@end
@interface UIViewController : UIResponder
@property(nonatomic, strong) UIView *view;
- (void)loadView;
- (void)viewDidLoad;
- (void)setNeedsUpdateOfSupportedInterfaceOrientations;
@end
@interface UIWindow : UIView
@property(nonatomic, strong) UIViewController *rootViewController;
- (void)makeKeyAndVisible;
@end
int UIApplicationMain(int argc, char *argv[], NSString *app, NSString *delegate);

@class WKWebView, WKUserContentController;
@protocol WKURLSchemeTask <NSObject>
@property(nonatomic, readonly, copy) NSURLRequest *request;
- (void)didReceiveResponse:(NSURLResponse *)response;
- (void)didReceiveData:(NSData *)data;
- (void)didFinish;
@end
@protocol WKURLSchemeHandler <NSObject>
- (void)webView:(WKWebView *)web startURLSchemeTask:(id<WKURLSchemeTask>)task;
- (void)webView:(WKWebView *)web stopURLSchemeTask:(id<WKURLSchemeTask>)task;
@end
@protocol WKNavigationDelegate <NSObject>
@end
@interface WKScriptMessage : NSObject
@property(nonatomic, readonly, copy) id<NSObject> body;
@end
@protocol WKScriptMessageHandler <NSObject>
- (void)userContentController:(WKUserContentController *)from didReceiveScriptMessage:(WKScriptMessage *)message;
@end
@interface WKUserScript : NSObject
- (instancetype)initWithSource:(NSString *)source injectionTime:(NSInteger)when forMainFrameOnly:(BOOL)main;
@end
@interface WKUserContentController : NSObject
- (void)addScriptMessageHandler:(id<WKScriptMessageHandler>)handler name:(NSString *)name;
- (void)addUserScript:(WKUserScript *)script;
@end
@interface WKWebViewConfiguration : NSObject
@property(nonatomic, strong) WKUserContentController *userContentController;
@property(nonatomic) BOOL allowsInlineMediaPlayback;
@property(nonatomic) NSUInteger mediaTypesRequiringUserActionForPlayback;
- (void)setURLSchemeHandler:(id<WKURLSchemeHandler>)handler forURLScheme:(NSString *)scheme;
@end
@interface WKWebView : UIView
@property(nonatomic, weak) id<WKNavigationDelegate> navigationDelegate;
@property(nonatomic, readonly, strong) UIScrollView *scrollView;
- (instancetype)initWithFrame:(CGRect)frame configuration:(WKWebViewConfiguration *)configuration;
- (id)loadRequest:(NSURLRequest *)request;
@end
#endif
