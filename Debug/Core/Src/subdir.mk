################################################################################
# Automatically-generated file. Do not edit!
# Toolchain: GNU Tools for STM32 (14.3.rel1)
################################################################################

# Add inputs and outputs from these tool invocations to the build variables 
C_SRCS += \
../Core/Src/ble_list.c \
../Core/Src/ble_music.c \
../Core/Src/ble_transport.c \
../Core/Src/bluenrg_gap_aci.c \
../Core/Src/bluenrg_gatt_aci.c \
../Core/Src/bluenrg_hal_aci.c \
../Core/Src/bluenrg_l2cap_aci.c \
../Core/Src/bluenrg_utils_small.c \
../Core/Src/hci_le.c \
../Core/Src/hci_tl.c \
../Core/Src/kws_features.c \
../Core/Src/kws_post.c \
../Core/Src/main.c \
../Core/Src/network.c \
../Core/Src/network_data.c \
../Core/Src/network_data_params.c \
../Core/Src/rhythm_session.c \
../Core/Src/rhythm_training.c \
../Core/Src/stm32l4xx_hal_msp.c \
../Core/Src/stm32l4xx_it.c \
../Core/Src/syscalls.c \
../Core/Src/sysmem.c \
../Core/Src/system_stm32l4xx.c \
../Core/Src/tuner.c \
../Core/Src/tuner_pitch.c \
../Core/Src/voice_control.c 

OBJS += \
./Core/Src/ble_list.o \
./Core/Src/ble_music.o \
./Core/Src/ble_transport.o \
./Core/Src/bluenrg_gap_aci.o \
./Core/Src/bluenrg_gatt_aci.o \
./Core/Src/bluenrg_hal_aci.o \
./Core/Src/bluenrg_l2cap_aci.o \
./Core/Src/bluenrg_utils_small.o \
./Core/Src/hci_le.o \
./Core/Src/hci_tl.o \
./Core/Src/kws_features.o \
./Core/Src/kws_post.o \
./Core/Src/main.o \
./Core/Src/network.o \
./Core/Src/network_data.o \
./Core/Src/network_data_params.o \
./Core/Src/rhythm_session.o \
./Core/Src/rhythm_training.o \
./Core/Src/stm32l4xx_hal_msp.o \
./Core/Src/stm32l4xx_it.o \
./Core/Src/syscalls.o \
./Core/Src/sysmem.o \
./Core/Src/system_stm32l4xx.o \
./Core/Src/tuner.o \
./Core/Src/tuner_pitch.o \
./Core/Src/voice_control.o 

C_DEPS += \
./Core/Src/ble_list.d \
./Core/Src/ble_music.d \
./Core/Src/ble_transport.d \
./Core/Src/bluenrg_gap_aci.d \
./Core/Src/bluenrg_gatt_aci.d \
./Core/Src/bluenrg_hal_aci.d \
./Core/Src/bluenrg_l2cap_aci.d \
./Core/Src/bluenrg_utils_small.d \
./Core/Src/hci_le.d \
./Core/Src/hci_tl.d \
./Core/Src/kws_features.d \
./Core/Src/kws_post.d \
./Core/Src/main.d \
./Core/Src/network.d \
./Core/Src/network_data.d \
./Core/Src/network_data_params.d \
./Core/Src/rhythm_session.d \
./Core/Src/rhythm_training.d \
./Core/Src/stm32l4xx_hal_msp.d \
./Core/Src/stm32l4xx_it.d \
./Core/Src/syscalls.d \
./Core/Src/sysmem.d \
./Core/Src/system_stm32l4xx.d \
./Core/Src/tuner.d \
./Core/Src/tuner_pitch.d \
./Core/Src/voice_control.d 


# Each subdirectory must supply rules for building sources it contributes
Core/Src/%.o Core/Src/%.su Core/Src/%.cyclo: ../Core/Src/%.c Core/Src/subdir.mk
	arm-none-eabi-gcc "$<" -mcpu=cortex-m4 -std=gnu11 -g3 -DDEBUG -DUSE_HAL_DRIVER -DSTM32L475xx -c -I../Core/Inc -I../Core/Inc/ai_runtime -I../Core/Inc/ble -I../Drivers/STM32L4xx_HAL_Driver/Inc -I../Drivers/STM32L4xx_HAL_Driver/Inc/Legacy -I../Drivers/CMSIS/Device/ST/STM32L4xx/Include -I../Drivers/CMSIS/Include -O0 -ffunction-sections -fdata-sections -Wall -fstack-usage -fcyclomatic-complexity -MMD -MP -MF"$(@:%.o=%.d)" -MT"$@" --specs=nano.specs -mfpu=fpv4-sp-d16 -mfloat-abi=hard -mthumb -o "$@"

clean: clean-Core-2f-Src

clean-Core-2f-Src:
	-$(RM) ./Core/Src/ble_list.cyclo ./Core/Src/ble_list.d ./Core/Src/ble_list.o ./Core/Src/ble_list.su ./Core/Src/ble_music.cyclo ./Core/Src/ble_music.d ./Core/Src/ble_music.o ./Core/Src/ble_music.su ./Core/Src/ble_transport.cyclo ./Core/Src/ble_transport.d ./Core/Src/ble_transport.o ./Core/Src/ble_transport.su ./Core/Src/bluenrg_gap_aci.cyclo ./Core/Src/bluenrg_gap_aci.d ./Core/Src/bluenrg_gap_aci.o ./Core/Src/bluenrg_gap_aci.su ./Core/Src/bluenrg_gatt_aci.cyclo ./Core/Src/bluenrg_gatt_aci.d ./Core/Src/bluenrg_gatt_aci.o ./Core/Src/bluenrg_gatt_aci.su ./Core/Src/bluenrg_hal_aci.cyclo ./Core/Src/bluenrg_hal_aci.d ./Core/Src/bluenrg_hal_aci.o ./Core/Src/bluenrg_hal_aci.su ./Core/Src/bluenrg_l2cap_aci.cyclo ./Core/Src/bluenrg_l2cap_aci.d ./Core/Src/bluenrg_l2cap_aci.o ./Core/Src/bluenrg_l2cap_aci.su ./Core/Src/bluenrg_utils_small.cyclo ./Core/Src/bluenrg_utils_small.d ./Core/Src/bluenrg_utils_small.o ./Core/Src/bluenrg_utils_small.su ./Core/Src/hci_le.cyclo ./Core/Src/hci_le.d ./Core/Src/hci_le.o ./Core/Src/hci_le.su ./Core/Src/hci_tl.cyclo ./Core/Src/hci_tl.d ./Core/Src/hci_tl.o ./Core/Src/hci_tl.su ./Core/Src/kws_features.cyclo ./Core/Src/kws_features.d ./Core/Src/kws_features.o ./Core/Src/kws_features.su ./Core/Src/kws_post.cyclo ./Core/Src/kws_post.d ./Core/Src/kws_post.o ./Core/Src/kws_post.su ./Core/Src/main.cyclo ./Core/Src/main.d ./Core/Src/main.o ./Core/Src/main.su ./Core/Src/network.cyclo ./Core/Src/network.d ./Core/Src/network.o ./Core/Src/network.su ./Core/Src/network_data.cyclo ./Core/Src/network_data.d ./Core/Src/network_data.o ./Core/Src/network_data.su ./Core/Src/network_data_params.cyclo ./Core/Src/network_data_params.d ./Core/Src/network_data_params.o ./Core/Src/network_data_params.su ./Core/Src/rhythm_session.cyclo ./Core/Src/rhythm_session.d ./Core/Src/rhythm_session.o ./Core/Src/rhythm_session.su ./Core/Src/rhythm_training.cyclo ./Core/Src/rhythm_training.d ./Core/Src/rhythm_training.o ./Core/Src/rhythm_training.su ./Core/Src/stm32l4xx_hal_msp.cyclo ./Core/Src/stm32l4xx_hal_msp.d ./Core/Src/stm32l4xx_hal_msp.o ./Core/Src/stm32l4xx_hal_msp.su ./Core/Src/stm32l4xx_it.cyclo ./Core/Src/stm32l4xx_it.d ./Core/Src/stm32l4xx_it.o ./Core/Src/stm32l4xx_it.su ./Core/Src/syscalls.cyclo ./Core/Src/syscalls.d ./Core/Src/syscalls.o ./Core/Src/syscalls.su ./Core/Src/sysmem.cyclo ./Core/Src/sysmem.d ./Core/Src/sysmem.o ./Core/Src/sysmem.su ./Core/Src/system_stm32l4xx.cyclo ./Core/Src/system_stm32l4xx.d ./Core/Src/system_stm32l4xx.o ./Core/Src/system_stm32l4xx.su ./Core/Src/tuner.cyclo ./Core/Src/tuner.d ./Core/Src/tuner.o ./Core/Src/tuner.su ./Core/Src/tuner_pitch.cyclo ./Core/Src/tuner_pitch.d ./Core/Src/tuner_pitch.o ./Core/Src/tuner_pitch.su ./Core/Src/voice_control.cyclo ./Core/Src/voice_control.d ./Core/Src/voice_control.o ./Core/Src/voice_control.su

.PHONY: clean-Core-2f-Src

