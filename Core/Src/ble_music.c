#include "main.h"
#include "ble_music.h"
#include "hci.h"
#include "hci_const.h"
#include "bluenrg_aci_const.h"
#include "hci_le.h"
#include "hci_tl.h"
#include "bluenrg_utils.h"
#include "bluenrg_gap.h"
#include "bluenrg_gap_aci.h"
#include "bluenrg_gatt_aci.h"
#include "bluenrg_hal_aci.h"
#include <string.h>
/* UUID: 71a70000/1/2-3c31-4e37-a634-3beed64d2ca1 (little endian). */
static const uint8_t service_uuid[16]={0xa1,0x2c,0x4d,0xd6,0xee,0x3b,0x34,0xa6,0x37,0x4e,0x31,0x3c,0x00,0x00,0xa7,0x71};
static const uint8_t command_uuid[16]={0xa1,0x2c,0x4d,0xd6,0xee,0x3b,0x34,0xa6,0x37,0x4e,0x31,0x3c,0x01,0x00,0xa7,0x71};
static const uint8_t state_uuid[16]={0xa1,0x2c,0x4d,0xd6,0xee,0x3b,0x34,0xa6,0x37,0x4e,0x31,0x3c,0x02,0x00,0xa7,0x71};
static uint16_t service,command_char,state_char;
static uint8_t enabled,connected,advertise,dirty,hw_new;
static uint8_t state[20]={3,0,2,60,0};
static char commands[8][21];
static unsigned command_head, command_tail;
static unsigned failures;
static uint8_t summary_packet[20], summary_pending;
static void event(void *p) {
 hci_uart_pckt *packet=p; if(packet->type!=HCI_EVENT_PKT)return;
 hci_event_pckt *h=(void*)packet->data;
 if(h->evt==EVT_DISCONN_COMPLETE){connected=0;advertise=1;return;}
 if(h->evt==EVT_LE_META_EVENT){evt_le_meta_event *m=(void*)h->data; if(m->subevent==EVT_LE_CONN_COMPLETE){connected=1;dirty=1;}return;}
 if(h->evt!=EVT_VENDOR)return;
 evt_blue_aci *b=(void*)h->data;
 if(b->ecode!=EVT_BLUE_GATT_ATTRIBUTE_MODIFIED)return;
 uint16_t handle;uint8_t len;uint8_t *data;
 if(hw_new){evt_gatt_attr_modified_IDB05A1 *a=(void*)b->data;handle=a->attr_handle;len=a->data_length;data=a->att_data;}
 else {evt_gatt_attr_modified_IDB04A1 *a=(void*)b->data;handle=a->attr_handle;len=a->data_length;data=a->att_data;}
 if(handle==command_char+1 && len>0 && len<=20) {
  unsigned next=(command_head+1U)%8U;
  if(next!=command_tail){memcpy(commands[command_head],data,len);commands[command_head][len]=0;command_head=next;}
 }
 if(handle==state_char+2)dirty=1;
}
void BLE_Music_Init(void){
 uint16_t gap,name,appearance; uint8_t hv=0,len=0,addr[6];uint16_t fv=0;
 hci_init(event,NULL); if(getBlueNRGVersion(&hv,&fv))return; hw_new=hv>0x30;
 if(hci_reset())return;
 HAL_Delay(100);
 if(aci_hal_read_config_data(CONFIG_DATA_RANDOM_ADDRESS,6,&len,addr)||len!=6||(addr[5]&0xc0)!=0xc0)return;
 if(aci_gatt_init())return;
 if(hw_new ? aci_gap_init_IDB05A1(GAP_PERIPHERAL_ROLE_IDB05A1,0,12,&gap,&name,&appearance) : aci_gap_init_IDB04A1(GAP_PERIPHERAL_ROLE_IDB04A1,&gap,&name,&appearance))return;
 if(aci_gatt_update_char_value(gap,name,0,11,(const uint8_t*)"MusicStudio"))return;
 if(aci_gatt_add_serv(UUID_TYPE_128,service_uuid,PRIMARY_SERVICE,8,&service))return;
 if(aci_gatt_add_char(service,UUID_TYPE_128,command_uuid,20,CHAR_PROP_WRITE,ATTR_PERMISSION_NONE,GATT_NOTIFY_ATTRIBUTE_WRITE,16,1,&command_char))return;
 if(aci_gatt_add_char(service,UUID_TYPE_128,state_uuid,20,CHAR_PROP_READ|CHAR_PROP_NOTIFY,ATTR_PERMISSION_NONE,0,16,0,&state_char))return;
 enabled=1;advertise=1;dirty=1;
}
void BLE_Music_Beat(void){state[2] ^= 8U;dirty=1;}
void BLE_Music_State(unsigned mode,unsigned run,unsigned bpm,unsigned sound){if(mode!=3U)summary_pending=0;state[1]=mode;state[2]=(state[2] & 8U) | (run ? 1U : 0U) | (sound ? 2U : 0U);state[3]=bpm;state[4]=bpm>>8;dirty=1;}
static void le32(unsigned offset,uint32_t x){for(unsigned i=0;i<4;i++)state[offset+i]=x>>(8*i);}
void BLE_Music_Tuner(unsigned status,uint32_t freq,uint32_t target,int16_t cents,const char *note){
 state[5]=status;le32(6,freq);le32(10,target);state[14]=(uint16_t)cents;state[15]=(uint16_t)cents>>8;memset(state+16,0,4);
 if(note)for(unsigned i=0;i<4 && note[i];i++)state[16+i]=note[i];
 dirty=1;
}
static void le16(unsigned offset, uint16_t value) { state[offset] = (uint8_t)value; state[offset+1] = (uint8_t)(value >> 8); }
void BLE_Music_Training(const RhythmStatus *s) {
 state[5]=s->pattern; state[6]=(s->ready & 0x7fU) | (s->active ? 0x80U : 0U); state[7]=(s->has_result ? (uint8_t)(s->rating + 1U) : 0U);
 le16(8,(uint16_t)s->error_ms); le16(10,s->score_tenths); le16(12,s->combo);
 le16(14,s->total); le16(16,s->threshold);
 /* During monitor mode the last two bytes carry peak; elsewhere they carry active and flags. */
 if (s->pattern == 4U) { le16(8,s->estimated_bpm); le16(18,s->peak); }
 else le16(18,s->max_combo);
 dirty=1;
}
void BLE_Music_TrainingSummary(const RhythmSummary *s) {
 memcpy(summary_packet,state,sizeof summary_packet);
 summary_packet[2] &= (uint8_t)~1U;
 summary_packet[5] = 0x80U;
 for (unsigned i=0; i<4; ++i) { summary_packet[6+i*2]=(uint8_t)s->counts[i]; summary_packet[7+i*2]=(uint8_t)(s->counts[i]>>8); }
 summary_packet[14]=(uint8_t)s->mean_tenths; summary_packet[15]=(uint8_t)((uint16_t)s->mean_tenths>>8);
 summary_packet[16]=(uint8_t)s->mean_abs_tenths; summary_packet[17]=(uint8_t)(s->mean_abs_tenths>>8);
 summary_packet[18]=(uint8_t)s->sd_tenths; summary_packet[19]=(uint8_t)(s->sd_tenths>>8);
 summary_pending=1;
}
void BLE_Music_Poll(void){
 if(!enabled)return;
 ble_transport_poll(); hci_user_evt_proc();
 if(command_tail!=command_head){char cmd[21];memcpy(cmd,commands[command_tail],sizeof cmd);command_tail=(command_tail+1U)%8U;Music_Command(cmd);}
 if(advertise){const char local[]={AD_TYPE_COMPLETE_LOCAL_NAME,'M','u','s','i','c','S','t','u','d','i','o'};if(!aci_gap_set_discoverable(ADV_IND,160,240,STATIC_RANDOM_ADDR,NO_WHITE_LIST_USE,sizeof local,local,0,NULL,0,0))advertise=0;}
 if(summary_pending) {
  if(!aci_gatt_update_char_value(service,state_char,0,sizeof summary_packet,summary_packet)){summary_pending=0;dirty=1;failures=0;}
  else if(++failures>=3)enabled=0;
 } else if(dirty){if(!aci_gatt_update_char_value(service,state_char,0,sizeof state,state)){dirty=0;failures=0;} else if(++failures>=3)enabled=0;}
}
