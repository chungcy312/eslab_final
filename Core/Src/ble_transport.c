#include "main.h"
#include "hci_tl.h"
#include <string.h>
extern SPI_HandleTypeDef hspi3;
static int32_t init(void *p) { (void)p; return 0; }
static int32_t reset(void) {
 HAL_GPIO_WritePin(SPBTLE_RF_SPI3_CSN_GPIO_Port,SPBTLE_RF_SPI3_CSN_Pin,GPIO_PIN_SET);
 HAL_GPIO_WritePin(SPBTLE_RF_RST_GPIO_Port,SPBTLE_RF_RST_Pin,GPIO_PIN_RESET); HAL_Delay(5);
 HAL_GPIO_WritePin(SPBTLE_RF_RST_GPIO_Port,SPBTLE_RF_RST_Pin,GPIO_PIN_SET); HAL_Delay(5); return 0;
}
static int32_t receive(uint8_t *buf,uint16_t size) {
 uint8_t tx[5]={0x0b,0,0,0,0},rx[5],ff=0xff; unsigned n=0;
 HAL_GPIO_WritePin(SPBTLE_RF_SPI3_CSN_GPIO_Port,SPBTLE_RF_SPI3_CSN_Pin,GPIO_PIN_RESET);
 if (HAL_SPI_TransmitReceive(&hspi3,tx,rx,5,20)==HAL_OK && rx[0]==2) {
  n=(unsigned)rx[3]|((unsigned)rx[4]<<8); if(n>size)n=size;
  for(unsigned i=0;i<n;i++) if(HAL_SPI_TransmitReceive(&hspi3,&ff,&buf[i],1,20)!=HAL_OK){n=0;break;}
 }
 HAL_GPIO_WritePin(SPBTLE_RF_SPI3_CSN_GPIO_Port,SPBTLE_RF_SPI3_CSN_Pin,GPIO_PIN_SET); return n;
}
static int32_t send(uint8_t *buf,uint16_t size) {
 uint8_t tx[5]={0x0a,0,0,0,0},rx[5]; uint32_t start=HAL_GetTick(); int ok;
 do {
  HAL_GPIO_WritePin(SPBTLE_RF_SPI3_CSN_GPIO_Port,SPBTLE_RF_SPI3_CSN_Pin,GPIO_PIN_RESET);
  ok=HAL_SPI_TransmitReceive(&hspi3,tx,rx,5,20)==HAL_OK && rx[0]==2 && rx[1]>=size;
  if(ok)ok=HAL_SPI_Transmit(&hspi3,buf,size,20)==HAL_OK;
  HAL_GPIO_WritePin(SPBTLE_RF_SPI3_CSN_GPIO_Port,SPBTLE_RF_SPI3_CSN_Pin,GPIO_PIN_SET);
 } while(!ok && HAL_GetTick()-start<20); return ok ? 0 : -1;
}
static int32_t tick(void){ return (int32_t)HAL_GetTick(); }
void hci_tl_lowlevel_init(void) { tHciIO io={0}; io.Init=init;io.Reset=reset;io.Receive=receive;io.Send=send;io.GetTick=tick;hci_register_io_bus(&io); }
void ble_transport_poll(void) { if(HAL_GPIO_ReadPin(SPBTLE_RF_IRQ_EXTI6_GPIO_Port,SPBTLE_RF_IRQ_EXTI6_Pin)==GPIO_PIN_SET) hci_notify_asynch_evt(NULL); }
