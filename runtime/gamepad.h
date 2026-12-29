#ifndef NFSIV_GAMEPAD_H
#define NFSIV_GAMEPAD_H
#include <stdint.h>
/* Buttons are named by position: A is the bottom one, B right, X left, Y top. */
enum { PAD_A=1, PAD_B=2, PAD_X=4, PAD_Y=8, PAD_LB=16, PAD_RB=32, PAD_BACK=64, PAD_START=128, PAD_LS=256, PAD_RS=512,
       PAD_UP=1024, PAD_DOWN=2048, PAD_LEFT=4096, PAD_RIGHT=8192 };
/* Sticks -1..1 with right and down positive, triggers 0..1. */
typedef struct { float lx, ly, rx, ry, lt, rt; uint32_t buttons; } Gamepad;
/* gamepad.m: the first connected controller. */
void gamepad_init(void);
int gamepad_wait(void);          /* is one connected; gives macOS a moment to find it at start-up */
int gamepad_read(Gamepad *);     /* 0 and a centred pad while none is connected */
void gamepad_pump(void);         /* main thread: Start is the Escape key */
void gamepad_test(const Gamepad *);
/* joystick.c: the same controller as the joystick DirectInput offers the game. */
enum { JOY_AXES=5, JOY_BUTTONS=9 };
int joystick_object(uint32_t offset, uint32_t *type, uint32_t *index, uint32_t *guid, char *name, unsigned size);
int joystick_property(uint32_t property, int by_offset, uint32_t object, uint32_t *value, int set);
void joystick_state(uint8_t out[80]);
#endif
