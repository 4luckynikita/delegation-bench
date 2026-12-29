// Read-only Apple Silicon SMC sampling. This private interface can change across macOS releases.
// Sensor families: https://github.com/sebhildebrandt/macos-smc/blob/main/docs/smc-keys.md
#import <Foundation/Foundation.h>
#import <IOKit/IOKitLib.h>
#include <poll.h>

typedef struct {
    uint32_t key;
    uint8_t reserved[24];
    struct { uint32_t size, type; uint8_t attributes; } info;
    uint8_t result, status, command;
    uint32_t index;
    uint8_t bytes[32];
} Request;
_Static_assert(sizeof(Request) == 80, "Unexpected SMC ABI");

static io_connect_t smc;

static bool readCommand(Request *request, Request *response) {
    size_t size = sizeof(*response);
    return IOConnectCallStructMethod(smc, 2, request, sizeof(*request), response, &size)
        == KERN_SUCCESS && size == sizeof(*response) && response->result == 0;
}

static NSNumber *sensor(const char *name) {
    uint32_t key;
    memcpy(&key, name, 4);
    Request query = {.key = ntohl(key), .command = 9}, result = {0};
    if (!readCommand(&query, &result) || result.info.size != 4 ||
        result.info.type != 'flt ') return nil;
    query.command = 5;
    query.info = result.info;
    if (!readCommand(&query, &result)) return nil;
    float value;
    memcpy(&value, result.bytes, sizeof(value));
    return isfinite(value) && value >= 0 ? @(value) : nil;
}

static NSNumber *peak(NSString *prefix, NSString *suffixes) {
    NSNumber *high = nil;
    for (NSString *suffix in [suffixes componentsSeparatedByString:@" "]) {
        NSString *name = [prefix stringByAppendingString:suffix];
        NSNumber *value = sensor(name.UTF8String);
        if (value.floatValue > high.floatValue && value.floatValue < 150) high = value;
    }
    return high;
}

static void sample(void) {
    NSMutableDictionary *row = [NSMutableDictionary dictionary];
    row[@"fan0_rpm"] = sensor("F0Ac");
    row[@"fan1_rpm"] = sensor("F1Ac");
    row[@"system_w"] = sensor("PSTR");
    row[@"p_core_c"] = peak(@"Tp", @"04 05 06 0C 0D 0E 0K 0L 0M 0R 0S 0T 0U 0V 0W 0a 0b 0c 0g 0h 0i 0m 0n 0o 0u 0v 0w 0y 0z 10 16 17 18 1E 1F 1G 1I 1J 1K 1Q 1R 1S");
    row[@"e_core_c"] = peak(@"Te", @"04 05 06 0G 0H 0I 0K 0L 0M 0P 0Q 0R 0S 0T 0U");
    row[@"gpu_c"] = peak(@"Tg", @"00 01 04 05 0C 0D 0K 0L 0y 0z 16 17 1E 1F 1s 1t 1x 1y 21 22 29 2A 2H 2I 33 34 3B 3C 3J 3K 3x 3y");
    row[@"thermal_state"] = @([NSProcessInfo processInfo].thermalState);
    NSData *json = [NSJSONSerialization dataWithJSONObject:row options:0 error:nil];
    if (!json || fwrite(json.bytes, 1, json.length, stdout) != json.length) exit(1);
    puts("");
    fflush(stdout);
}

int main(void) {
    io_service_t svc = IOServiceGetMatchingService(kIOMainPortDefault, IOServiceMatching("AppleSMC"));
    if (!svc) return 1;
    kern_return_t status = IOServiceOpen(svc, mach_task_self(), 0, &smc);
    IOObjectRelease(svc);
    if (status != KERN_SUCCESS) return 2;
    struct pollfd input = {.fd = STDIN_FILENO, .events = POLLIN};
    do {
        @autoreleasepool { sample(); }
    } while (poll(&input, 1, 5000) == 0);
    IOServiceClose(smc);
    return 0;
}
