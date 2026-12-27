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
typedef struct { unsigned long state; id __unsafe_unretained *itemsPtr; unsigned long *mutationsPtr; unsigned long extra[5]; } NSFastEnumerationState;
@class NSString, NSError;

@protocol NSObject
- (NSString *)description;
@end
__attribute__((objc_root_class)) @interface NSObject <NSObject>
+ (instancetype)alloc;
- (instancetype)init;
- (void)performSelector:(SEL)what withObject:(id)object afterDelay:(double)seconds;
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
@class NSData;
@interface NSString (More)
- (BOOL)hasPrefix:(NSString *)start;
- (instancetype)initWithData:(NSData *)data encoding:(NSUInteger)encoding;
@end
@interface NSArray : NSObject
+ (instancetype)arrayWithObjects:(const id[])objects count:(NSUInteger)count;
- (NSUInteger)countByEnumeratingWithState:(NSFastEnumerationState *)state objects:(id __unsafe_unretained [])buffer count:(NSUInteger)count;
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
@property(readonly, copy) NSString *absoluteString;
+ (instancetype)URLWithString:(NSString *)text;
@end
@interface NSURLRequest : NSObject
@property(readonly, copy) NSURL *URL;
+ (instancetype)requestWithURL:(NSURL *)url;
@end
@interface NSURLResponse : NSObject
@property(readonly, copy) NSURL *URL;
@end
@interface NSURLSessionDataTask : NSObject
- (void)resume;
- (void)cancel;
@end
@interface NSURLSession : NSObject
@property(class, readonly, strong) NSURLSession *sharedSession;
- (NSURLSessionDataTask *)dataTaskWithURL:(NSURL *)url completionHandler:(void (^)(NSData *data, NSURLResponse *response, NSError *error))handler;
@end
@interface NSJSONSerialization : NSObject
+ (NSData *)dataWithJSONObject:(id)object options:(NSUInteger)options error:(NSError **)error;
@end
@interface NSOperationQueue : NSObject
@property(class, readonly, strong) NSOperationQueue *mainQueue;
- (void)addOperationWithBlock:(void (^)(void))block;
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
@property(class, nonatomic, readonly) UIApplication *sharedApplication;
@property(nonatomic, getter=isIdleTimerDisabled) BOOL idleTimerDisabled;
- (void)openURL:(NSURL *)url options:(NSDictionary *)options completionHandler:(void (^)(BOOL done))handler;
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
@property(nonatomic, readonly, copy) NSString *name;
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
- (void)evaluateJavaScript:(NSString *)script completionHandler:(void (^)(id result, NSError *error))handler;
@end
#endif
