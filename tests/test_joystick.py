from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class JoystickTests(unittest.TestCase):
    def test_controller_is_the_joystick_the_game_looks_for(self):
        """The calls nfs4.exe makes: enumerate type 4, create, read its objects, dead zones and state."""
        with tempfile.TemporaryDirectory() as t:
            directory = Path(t)
            source = directory / 'check.c'
            source.write_text(r'''
#include "runtime/com.c"
#include "runtime/joystick.c"
uint8_t *g_mem;
uint8_t g_cbits[1u<<15];
uint32_t g_watch_prev_ip;
CPU *g_cur_cpu;
void *guest_ptr(uint32_t p,uint64_t n){if(p+n>65536)abort();return g_mem+p;}
int mem_valid(uint32_t p,uint64_t n){return p+n<=65536;}
uint32_t win32_alloc(uint32_t n,int z){static uint32_t next=8192;uint32_t p=next;next+=n;if(next>65536)abort();return p;}
void gheap_free(int h,uint32_t p){}
int sound_platform_call(CPU *c,const char*d,const char*n,uint32_t*out){return 0;}
static Gamepad pad;static int present,expect_failure;
void runtime_fail(CPU *c,const char *why,uint32_t v){exit(expect_failure?0:22);}
int gamepad_wait(void){return present;}
int gamepad_read(Gamepad *out){*out=pad;return present;}
static unsigned found;static uint32_t guid_at;
uint32_t call_guest(CPU *c,uint32_t fn,int n,const uint32_t *args){
 if(MR32(args[0]+36)!=0x204||strcmp((char*)g_mem+args[0]+300,"Game Controller"))exit(20);
 found++;memcpy(g_mem+6000,g_mem+args[0]+4,16);return 1;
}
static CPU cpu;
static uint32_t call(unsigned family,unsigned slot,unsigned n,uint32_t self,uint32_t a,uint32_t b,uint32_t c,uint32_t d){
 uint32_t v[]={0xdeadc0de,self,a,b,c,d};cpu.esp=64;for(unsigned i=0;i<6;i++)MR32(64+4*i)=v[i];
 com_call(&cpu,0xe1000000u+(family<<12)+slot);if(cpu.esp!=68+4*n)exit(21);return cpu.eax;
}
#define CHECK(n,x) do{if(!(x))return n;}while(0)
int main(void){
 g_mem=calloc(1,65536);g_cur_cpu=&cpu;
 uint32_t di=com_object(1,0);
 call(1,4,5,di,4,1234,di,1);CHECK(1,found==0);           /* keyboard users keep their controls */
 present=1;call(1,4,5,di,4,1234,di,1);CHECK(2,found==1);
 CHECK(3,!call(1,3,4,di,6000,6100,0,0));uint32_t joy=MR32(6100);
 MR32(7000)=44;CHECK(4,!call(2,3,2,joy,7000,0,0,0));
 CHECK(5,MR32(7004)==1&&MR32(7012)==JOY_AXES&&MR32(7016)==JOY_BUTTONS&&MR32(7020)==1);
 unsigned axes_found=0,buttons_found=0;
 for(unsigned i=0;i<8;i++){MR32(7100)=316;axes_found+=!call(2,14,4,joy,7100,4*i,1,0);}
 for(unsigned i=0;i<32;i++){MR32(7100)=316;buttons_found+=!call(2,14,4,joy,7100,48+i,1,0);}
 MR32(7100)=316;CHECK(6,axes_found==JOY_AXES&&buttons_found==JOY_BUTTONS&&!call(2,14,4,joy,7100,32,1,0));
 CHECK(7,call(2,9,3,joy,80,7500,0,0)==0x8007000c);call(2,7,1,joy,0,0,0,0);
#define STATE() CHECK(8,!call(2,9,3,joy,80,7500,0,0))
 STATE();CHECK(9,MR32(7500)==32767&&MR32(7504)==32767&&MR32(7532)==0xffffffff&&!g_mem[7548]);
 pad=(Gamepad){.lx=1,.rt=1,.buttons=PAD_A|PAD_UP|PAD_RIGHT};STATE();
 CHECK(10,MR32(7500)==65535&&MR32(7504)==0&&MR32(7532)==4500&&g_mem[7548]==128&&!g_mem[7549]);
 pad=(Gamepad){.lx=-1,.lt=1};STATE();CHECK(11,MR32(7500)==0&&MR32(7504)==65535);
 pad=(Gamepad){.rt=.5};STATE();uint32_t half=MR32(7504);CHECK(12,half>15000&&half<18500);
 pad=(Gamepad){.lx=.09,.rt=.02};STATE();CHECK(13,MR32(7500)==32767&&MR32(7504)==32767);
 MR32(7600)=20;MR32(7604)=16;MR32(7608)=0;MR32(7612)=1;MR32(7616)=5000;
 CHECK(14,!call(2,6,3,joy,5,7600,0,0));
 pad=(Gamepad){.lx=.4,.rt=.4};STATE();CHECK(15,MR32(7500)==32767&&MR32(7504)<25000);
 MR32(7616)=0;CHECK(16,!call(2,5,3,joy,5,7600,0,0)&&MR32(7616)==5000);
 MR32(7608)=8;CHECK(17,call(2,5,3,joy,5,7600,0,0)==0x80070057);
 CHECK(18,!call(2,25,1,joy,0,0,0,0));
 /* A damaged object must stop the game, not read past the device table. */
 expect_failure=1;MR32(joy+28)=1000;MR32(7000)=44;call(2,3,2,joy,7000,0,0,0);
 return 19;
}
''')
            binary = directory / 'check'
            subprocess.run(['clang', '-w', '-I', str(ROOT), '-I', str(ROOT / 'runtime'), '-Wl,-undefined,dynamic_lookup',
                            str(source), '-o', str(binary)], check=True, capture_output=True)
            result = subprocess.run([str(binary)], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
