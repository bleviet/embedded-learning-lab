/* Lab H2: FreeRTOS configuration for NEORV32 (100 MHz, CLINT machine timer).
 * Derived from NEORV32's sw/example/freeRTOS/FreeRTOSConfig.h, cut down to what
 * the lab uses: preemptive priorities, task notifications, a 1 ms tick. */
#ifndef FREERTOS_CONFIG_H
#define FREERTOS_CONFIG_H

/* CLINT (NEORV32_CLINT_BASE = 0xFFF40000): mtime and mtimecmp, for the tick */
#define configMTIME_BASE_ADDRESS                ( 0xFFF40000u + 0xbff8u )
#define configMTIMECMP_BASE_ADDRESS             ( 0xFFF40000u + 0x4000u )
#define configISR_STACK_SIZE_WORDS              ( 256 )

#define configUSE_PREEMPTION                    ( 1 )  /* a ready task of higher priority runs at once */
#define configUSE_TIME_SLICING                  ( 1 )
#define configCPU_CLOCK_HZ                      ( 100000000 )
#define configTICK_RATE_HZ                      ( 1000 ) /* 1 ms = 100000 cycles */
#define configMAX_PRIORITIES                    ( 5 )
#define configMINIMAL_STACK_SIZE                ( 128 )  /* words */
#define configTOTAL_HEAP_SIZE                   ( 8192 ) /* bytes, for task stacks and control blocks */
#define configMAX_TASK_NAME_LEN                 ( 8 )
#define configTICK_TYPE_WIDTH_IN_BITS           TICK_TYPE_WIDTH_32_BITS
#define configIDLE_SHOULD_YIELD                 ( 0 )
#define configUSE_IDLE_HOOK                     ( 0 )
#define configUSE_TICK_HOOK                     ( 0 )
#define configUSE_MUTEXES                       ( 0 )
#define configUSE_COUNTING_SEMAPHORES           ( 0 )
#define configUSE_TASK_NOTIFICATIONS            ( 1 )
#define configUSE_TIMERS                        ( 0 )
#define configUSE_CO_ROUTINES                   ( 0 )
#define configUSE_PORT_OPTIMISED_TASK_SELECTION ( 1 )
#define configCHECK_FOR_STACK_OVERFLOW          ( 0 )
#define configUSE_MALLOC_FAILED_HOOK            ( 0 )
#define configSUPPORT_DYNAMIC_ALLOCATION        ( 1 )
#define configSUPPORT_STATIC_ALLOCATION         ( 0 )

#define INCLUDE_vTaskDelay                      ( 1 )

#define configASSERT( x ) if( ( x ) == 0 ) { __asm volatile( "ebreak" ); }

#endif /* FREERTOS_CONFIG_H */
