/* The game controller as a DirectInput 5 joystick (DIJOYSTATE, axes 0..65535).
 *
 * The game knows joysticks: it has a Controls menu, dead zones and default
 * layouts. For a plain stick the defaults are X steers, Y up is gas and Y down
 * is brake, and the buttons in the order below are handbrake, camera, shift up,
 * shift down, horn, reset car, S key and lights. So the triggers share Y, which
 * makes them analog without any setup. */
#include "gamepad.h"
#include <string.h>
#include <stdio.h>

static const struct { uint32_t offset, guid; const char *name; } axes[JOY_AXES]={
    {0,0xa36d02e0,"Steering"},{4,0xa36d02e1,"Triggers"},{12,0xa36d02f4,"Right stick X"},
    {16,0xa36d02f5,"Right stick Y"},{20,0xa36d02e3,"Left stick Y"}};
static const struct { uint32_t bit; const char *name; } buttons[JOY_BUTTONS]={
    {PAD_A,"A"},{PAD_Y,"Y"},{PAD_RB,"RB"},{PAD_LB,"LB"},{PAD_X,"X"},{PAD_BACK,"Back"},{PAD_RS,"Right stick"},{PAD_B,"B"},{PAD_LS,"Left stick"}};
/* Hundredths of a percent, as DirectInput counts them. The game shows and changes them. */
static uint32_t dead_zone[JOY_AXES]={1000,300,1000,1000,1000};
static uint32_t saturation[JOY_AXES]={10000,10000,10000,10000,10000};

int joystick_object(uint32_t offset,uint32_t *type,uint32_t *index,uint32_t *guid,char *name,unsigned size){
    for(unsigned i=0;i<JOY_AXES;i++)if(axes[i].offset==offset){
        *type=2;*index=offset/4;*guid=axes[i].guid;snprintf(name,size,"%s",axes[i].name);return 1;
    }
    if(offset==32){*type=16;*index=0;*guid=0xa36d02f2;snprintf(name,size,"D-pad");return 1;}
    if(offset>=48&&offset<48+JOY_BUTTONS){
        *type=4;*index=offset-48;*guid=0xa36d02f0;snprintf(name,size,"%s",buttons[*index].name);return 1;
    }
    return 0;
}
/* Property 5 is the dead zone and 6 the saturation, of one axis or of all. */
int joystick_property(uint32_t property,int by_offset,uint32_t object,uint32_t *value,int set){
    uint32_t *values=property==5?dead_zone:property==6?saturation:NULL;
    if(!values||(set&&*value>10000))return 0;
    int found=0;
    for(unsigned i=0;i<JOY_AXES;i++)if(!by_offset||axes[i].offset==object){
        if(set)values[i]=*value;else *value=values[i];
        found=1;
    }
    return found;
}
static uint32_t scale(unsigned axis,float value){
    float size=value<0?-value:value,low=dead_zone[axis]/10000.f,high=saturation[axis]/10000.f;
    if(!(size>low))return 32767;
    size=size>=high?1:(size-low)/(high-low);
    return value<0?(uint32_t)(32767-size*32767):(uint32_t)(32767+size*32768);
}
void joystick_state(uint8_t out[80]){
    Gamepad pad;gamepad_read(&pad);
    memset(out,0,80);
    uint32_t *v=(uint32_t *)out;
    const float values[JOY_AXES]={pad.lx,pad.lt-pad.rt,pad.rx,pad.ry,pad.ly};
    for(unsigned i=0;i<JOY_AXES;i++)v[axes[i].offset/4]=scale(i,values[i]);
    /* Clockwise from up in hundredths of a degree, -1 is centred. */
    static const uint32_t directions[3][3]={{31500,0,4500},{27000,0xffffffff,9000},{22500,18000,13500}};
    int x=!!(pad.buttons&PAD_RIGHT)-!!(pad.buttons&PAD_LEFT),y=!!(pad.buttons&PAD_DOWN)-!!(pad.buttons&PAD_UP);
    v[8]=directions[y+1][x+1];v[9]=v[10]=v[11]=0xffffffff;
    for(unsigned i=0;i<JOY_BUTTONS;i++)if(pad.buttons&buttons[i].bit)out[48+i]=128;
}
