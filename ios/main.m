// Summer Riichi for iPhone and iPad: a full-screen page that runs the game from the files inside
// the app, just like the Android version. No internet needed, except to play online.
//
// Only what is used from Apple's frameworks is declared here, so this also builds without a Mac
// (see build_ipa.sh). The real frameworks are the ones on the phone.
#import "apple.h"

static NSString *const HOME = @"riichi://game/";

// ---- hands the page its files
@interface Files : NSObject <WKURLSchemeHandler>
@end

@implementation Files
- (NSString *)typeOf:(NSString *)path {
    NSDictionary *types = @{@"html": @"text/html; charset=utf-8", @"js": @"text/javascript; charset=utf-8",
        @"wasm": @"application/wasm", @"json": @"application/json", @"png": @"image/png", @"jpg": @"image/jpeg",
        @"webp": @"image/webp", @"ttf": @"font/ttf", @"m4a": @"audio/mp4", @"mp4": @"video/mp4",
        @"py": @"text/plain; charset=utf-8"};
    NSString *type = types[path.pathExtension];
    return type ? type : @"application/octet-stream";
}

- (void)webView:(WKWebView *)web startURLSchemeTask:(id<WKURLSchemeTask>)task {
    NSURL *url = task.request.URL;
    NSString *path = url.path;
    NSData *data = nil;
    if (path.length && [path rangeOfString:@".."].length == 0) {
        NSString *file = [[NSBundle.mainBundle.resourcePath stringByAppendingPathComponent:@"web"] stringByAppendingPathComponent:path];
        data = [NSData dataWithContentsOfFile:file options:1 error:NULL];      // 1: mapped, not copied
    }
    NSDictionary *about = @{@"Content-Type": data ? [self typeOf:path] : @"text/plain", @"Cache-Control": @"no-store",
        @"Content-Length": [NSString stringWithFormat:@"%lu", (unsigned long)data.length]};
    [task didReceiveResponse:[[NSHTTPURLResponse alloc] initWithURL:url statusCode:data ? 200 : 404
                                                         HTTPVersion:@"HTTP/1.1" headerFields:about]];
    [task didReceiveData:data ? data : [NSData data]];
    [task didFinish];
}

- (void)webView:(WKWebView *)web stopURLSchemeTask:(id<WKURLSchemeTask>)task {
    // every file is handed over in one go, so there is never anything to stop
}
@end

// ---- the screen
@interface Screen : UIViewController <WKScriptMessageHandler, WKNavigationDelegate>
@property(nonatomic, strong) WKWebView *web;
@property(nonatomic, strong) NSString *way;
@property(nonatomic) int stops;
@end

@implementation Screen
- (void)loadView {
    self.way = @"auto";
    WKWebViewConfiguration *setup = [[WKWebViewConfiguration alloc] init];
    [setup setURLSchemeHandler:[[Files alloc] init] forURLScheme:@"riichi"];
    setup.allowsInlineMediaPlayback = YES;
    setup.mediaTypesRequiringUserActionForPlayback = 0;
    // what the page can ask for: to follow the way the phone is held, or to stay one way
    // ... to show a site in Safari, and to fetch a page that somebody wants music from
    for (NSString *name in @[@"turn", @"open", @"read"]) [setup.userContentController addScriptMessageHandler:self name:name];
    [setup.userContentController addUserScript:[[WKUserScript alloc]
        initWithSource:@"window.IOS=true; window.host={turn:way=>webkit.messageHandlers.turn.postMessage(String(way)),"
                        "open:url=>webkit.messageHandlers.open.postMessage(String(url)),read:url=>webkit.messageHandlers.read.postMessage(String(url))};"
         injectionTime:0 forMainFrameOnly:YES]];

    UIColor *ground = [UIColor colorWithRed:22 / 255.0 green:36 / 255.0 blue:31 / 255.0 alpha:1];
    WKWebView *web = [[WKWebView alloc] initWithFrame:UIScreen.mainScreen.bounds configuration:setup];
    web.navigationDelegate = self;
    web.opaque = NO;
    web.backgroundColor = ground;
    web.scrollView.backgroundColor = ground;
    web.scrollView.scrollEnabled = NO;
    web.scrollView.bounces = NO;
    web.scrollView.contentInsetAdjustmentBehavior = 2;      // never: the game keeps clear of the notch itself
    self.web = web;
    self.view = web;
}

- (void)viewDidLoad {
    [super viewDidLoad];
    [self openPage:@"index.html"];
}

- (void)openPage:(NSString *)page {
    [self.web loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:[HOME stringByAppendingString:page]]]];
}

// the page was stopped, usually to free memory: start it again with a lighter picture
- (void)webViewWebContentProcessDidTerminate:(WKWebView *)web {
    self.stops += 1;
    if (self.stops <= 3) [self openPage:@"index.html#light"];
}

- (void)userContentController:(WKUserContentController *)from didReceiveScriptMessage:(WKScriptMessage *)message {
    NSString *said = [message.body description];
    if ([message.name isEqualToString:@"open"]) {
        if ([said hasPrefix:@"https://"] && [NSURL URLWithString:said])
            [UIApplication.sharedApplication openURL:[NSURL URLWithString:said] options:@{} completionHandler:nil];
        return;
    }
    if ([message.name isEqualToString:@"read"]) {
        if ([said hasPrefix:@"https://"]) [self read:said];
        return;
    }
    self.way = said;
    [self setNeedsUpdateOfSupportedInterfaceOrientations];
}

- (void)read:(NSString *)link {
    NSURL *url = [NSURL URLWithString:link];
    if (!url) return;
    NSURLSessionDataTask *task = [NSURLSession.sharedSession dataTaskWithURL:url
        completionHandler:^(NSData *data, NSURLResponse *response, NSError *error) {
            NSString *text = data && data.length < 3000000 ? [[NSString alloc] initWithData:data encoding:4] : nil;    // 4: UTF-8
            NSArray *answer = @[link, @{@"url": text ? response.URL.absoluteString : link, @"text": text ? text : @""}];
            NSData *packed = [NSJSONSerialization dataWithJSONObject:answer options:0 error:NULL];
            NSString *call = [NSString stringWithFormat:@"gotPage(...%@)", [[NSString alloc] initWithData:packed encoding:4]];
            [NSOperationQueue.mainQueue addOperationWithBlock:^{ [self.web evaluateJavaScript:call completionHandler:nil]; }];
        }];
    [task resume];
    [task performSelector:@selector(cancel) withObject:nil afterDelay:15];      // a station never ends
}

- (NSUInteger)supportedInterfaceOrientations {
    if ([self.way isEqualToString:@"portrait"]) return 1 << 1;
    if ([self.way isEqualToString:@"landscape"]) return 1 << 3 | 1 << 4;
    return 1 << 1 | 1 << 3 | 1 << 4;
}

- (BOOL)prefersStatusBarHidden { return YES; }
- (BOOL)prefersHomeIndicatorAutoHidden { return YES; }
- (NSUInteger)preferredScreenEdgesDeferringSystemGestures { return 15; }    // a swipe near the edge is a play first
@end

// ---- the app
@interface AppDelegate : UIResponder <UIApplicationDelegate>
@property(nonatomic, strong) UIWindow *window;
@end

@implementation AppDelegate
- (BOOL)application:(UIApplication *)app didFinishLaunchingWithOptions:(NSDictionary *)options {
    app.idleTimerDisabled = YES;            // the screen stays on while you think
    self.window = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    self.window.rootViewController = [[Screen alloc] init];
    [self.window makeKeyAndVisible];
    return YES;
}
@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, @"AppDelegate");
    }
}
