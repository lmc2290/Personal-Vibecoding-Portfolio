/* USER CODE BEGIN Header */

/**

  ******************************************************************************

  * @file    usart.h

  * @brief   This file contains all the function prototypes for

  *          the usart.c file

  ******************************************************************************

  * @attention

  *

  * Copyright (c) 2025 STMicroelectronics.

  * All rights reserved.

  *

  * This software is licensed under terms that can be found in the LICENSE file

  * in the root directory of this software component.

  * If no LICENSE file comes with this software, it is provided AS-IS.

  *

  ******************************************************************************

  */

/* USER CODE END Header */

/* Define to prevent recursive inclusion -------------------------------------*/

#ifndef __USART_H__

#define __USART_H__



#ifdef __cplusplus

extern "C" {

#endif



/* Includes ------------------------------------------------------------------*/

#include "main.h"



/* USER CODE BEGIN Includes */



/* USER CODE END Includes */



extern UART_HandleTypeDef huart3;



extern UART_HandleTypeDef huart6;



/* USER CODE BEGIN Private defines */



/* USER CODE END Private defines */



void MX_USART3_UART_Init(void);

void MX_USART6_UART_Init(void);



/* USER CODE BEGIN Prototypes */



/**

  * @brief  直接将雷达原始数据转发给主控

  * @param  data: 指向要发送的数据缓冲区

  * @param  length: 数据长度

  * @retval HAL状态

  */

HAL_StatusTypeDef Radar_Data_Forward(uint8_t *data, uint16_t length);



/**

  * @brief  将雷达原始数据以数组形式发送给上位机（通过蓝牙）

  * @param  data: 指向要发送的数据缓冲区

  * @param  length: 数据长度

  * @retval HAL状态

  */

HAL_StatusTypeDef Radar_Data_SendToPC(uint8_t *data, uint16_t length);



/* USER CODE END Prototypes */



#ifdef __cplusplus

}

#endif



#endif /* __USART_H__ */



