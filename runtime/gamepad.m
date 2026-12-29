/* Reads the first connected controller through GameController.framework. */
#import <GameController/GameController.h>
#include "gamepad.h"
#include "input.h"
#include <os/lock.h>
#include <time.h>
#include <unistd.h>

static os_unfair_lock lock=OS_UNFAIR_LOCK_INIT;
static Gamepad test_pad;
static int test_connected;
static uint64_t started;

static GCExtendedGamepad *connected_pad(void){
    for(GCController *controller in GCController.controllers)if(controller.extendedGamepad)return controller.extendedGamepad;
    return nil;
}
void gamepad_init(void){
    started=clock_gettime_nsec_np(CLOCK_MONOTONIC);
    /* The first use starts the search. Results arrive on the main run loop. */
    (void)GCController.controllers;
}
static int connected(void){
    os_unfair_lock_lock(&lock);int test=test_connected;os_unfair_lock_unlock(&lock);
    if(test)return 1;
    @autoreleasepool{return connected_pad()!=nil;}
}
/* The game looks for joysticks only once, so a controller that is already on
   must not be missed because macOS has not reported it yet. */
int gamepad_wait(void){
    while(!connected()){
        if(clock_gettime_nsec_np(CLOCK_MONOTONIC)-started>1500000000ull)return 0;
        usleep(20000);
    }
    return 1;
}
int gamepad_read(Gamepad *out){
    *out=(Gamepad){0};
    os_unfair_lock_lock(&lock);
    int test=test_connected;if(test)*out=test_pad;
    os_unfair_lock_unlock(&lock);
    if(test)return 1;
    @autoreleasepool{
        GCExtendedGamepad *pad=connected_pad();
        if(!pad)return 0;
        if(!input_focused())return 1;
        out->lx=pad.leftThumbstick.xAxis.value;out->ly=-pad.leftThumbstick.yAxis.value;
        out->rx=pad.rightThumbstick.xAxis.value;out->ry=-pad.rightThumbstick.yAxis.value;
        out->lt=pad.leftTrigger.value;out->rt=pad.rightTrigger.value;
        out->buttons=(pad.buttonA.pressed?PAD_A:0)|(pad.buttonB.pressed?PAD_B:0)|(pad.buttonX.pressed?PAD_X:0)|(pad.buttonY.pressed?PAD_Y:0)
            |(pad.leftShoulder.pressed?PAD_LB:0)|(pad.rightShoulder.pressed?PAD_RB:0)
            |(pad.buttonOptions.pressed?PAD_BACK:0)|(pad.buttonMenu.pressed?PAD_START:0)
            |(pad.leftThumbstickButton.pressed?PAD_LS:0)|(pad.rightThumbstickButton.pressed?PAD_RS:0)
            |(pad.dpad.up.pressed?PAD_UP:0)|(pad.dpad.down.pressed?PAD_DOWN:0)|(pad.dpad.left.pressed?PAD_LEFT:0)|(pad.dpad.right.pressed?PAD_RIGHT:0);
        return 1;
    }
}
void gamepad_pump(void){
    static int held;
    Gamepad pad;gamepad_read(&pad);
    int down=!!(pad.buttons&PAD_START);
    if(down!=held){held=down;input_key(1,27,down);}
}
/* NFSIV_CONTROL stands in for a real controller in repeatable tests. */
void gamepad_test(const Gamepad *pad){
    os_unfair_lock_lock(&lock);test_connected=!!pad;if(pad)test_pad=*pad;os_unfair_lock_unlock(&lock);
}
