/* USER CODE BEGIN Header */

/**

  ******************************************************************************

  * @file    usart.c

  * @brief   This file provides code for the configuration

  *          of the USART instances.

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

/* Includes ------------------------------------------------------------------*/

#include "usart.h"



/* USER CODE BEGIN 0 */



/* USER CODE END 0 */



UART_HandleTypeDef huart3;

UART_HandleTypeDef huart6;

DMA_HandleTypeDef hdma_usart3_rx;

DMA_HandleTypeDef hdma_usart3_tx;



/* USART3 init function */



void MX_USART3_UART_Init(void)

{

  /* USER CODE BEGIN USART3_Init 0 */

  uint8_t rx_buf[64];

  char cmd[] = "AT+BAUD=921600,E\r\n"; // 修改为你需要的波特率和校验位

  /* USER CODE END USART3_Init 0 */



  /* USER CODE BEGIN USART3_Init 1 */

  // === 第1步：初始化当前UART参数（必须先与蓝牙模块匹配） ===

  huart3.Instance = USART3;

  huart3.Init.BaudRate = 9600;   // 先用模块出厂默认波特率

  huart3.Init.WordLength = UART_WORDLENGTH_8B;

  huart3.Init.StopBits = UART_STOPBITS_1;

  huart3.Init.Parity = UART_PARITY_NONE;

  huart3.Init.Mode = UART_MODE_TX_RX;

  huart3.Init.HwFlowCtl = UART_HWCONTROL_NONE;

  huart3.Init.OverSampling = UART_OVERSAMPLING_16;

  if (HAL_UART_Init(&huart3) != HAL_OK)

  {

    Error_Handler();

  }



  // === 第2步：发送AT指令修改蓝牙模块波特率与校验位 ===

  HAL_UART_Transmit(&huart3, (uint8_t*)cmd, strlen(cmd), HAL_MAX_DELAY);

  HAL_Delay(500); // 等待蓝牙模块返回并重启



  // 可选：接收蓝牙返回字符串

  memset(rx_buf, 0, sizeof(rx_buf));

  HAL_UART_Receive(&huart3, rx_buf, sizeof(rx_buf), 1000);

  // 这里可以添加调试输出，比如 printf("%s", rx_buf);



  // === 第3步：重新初始化UART，匹配蓝牙新参数 ===

  huart3.Init.BaudRate = 921600;           // 与AT指令中一致

  if (HAL_UART_Init(&huart3) != HAL_OK)

  {

    Error_Handler();

  }



  /* USER CODE END USART3_Init 1 */



  /* USER CODE BEGIN USART3_Init 2 */

  // 可选：此处可以打印“UART重新配置成功”

  /* USER CODE END USART3_Init 2 */

}



/* USART6 init function */



void MX_USART6_UART_Init(void)

{



  /* USER CODE BEGIN USART6_Init 0 */



  /* USER CODE END USART6_Init 0 */



  /* USER CODE BEGIN USART6_Init 1 */



  /* USER CODE END USART6_Init 1 */

  huart6.Instance = USART6;

  huart6.Init.BaudRate = 460800;

  huart6.Init.WordLength = UART_WORDLENGTH_8B;

  huart6.Init.StopBits = UART_STOPBITS_1;

  huart6.Init.Parity = UART_PARITY_NONE;

  huart6.Init.Mode = UART_MODE_TX_RX;

  huart6.Init.HwFlowCtl = UART_HWCONTROL_NONE;

  huart6.Init.OverSampling = UART_OVERSAMPLING_16;

  if (HAL_UART_Init(&huart6) != HAL_OK)

  {

    Error_Handler();

  }

  /* USER CODE BEGIN USART6_Init 2 */



  /* USER CODE END USART6_Init 2 */



}



void HAL_UART_MspInit(UART_HandleTypeDef* uartHandle)

{



  GPIO_InitTypeDef GPIO_InitStruct = {0};

  if(uartHandle->Instance==USART3)

  {

  /* USER CODE BEGIN USART3_MspInit 0 */



  /* USER CODE END USART3_MspInit 0 */

    /* USART3 clock enable */

    __HAL_RCC_USART3_CLK_ENABLE();



    __HAL_RCC_GPIOC_CLK_ENABLE();

    /**USART3 GPIO Configuration

    PC10     ------> USART3_TX

    PC11     ------> USART3_RX

    */

    GPIO_InitStruct.Pin = GPIO_PIN_10|GPIO_PIN_11;

    GPIO_InitStruct.Mode = GPIO_MODE_AF_PP;

    GPIO_InitStruct.Pull = GPIO_NOPULL;

    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_VERY_HIGH;

    GPIO_InitStruct.Alternate = GPIO_AF7_USART3;

    HAL_GPIO_Init(GPIOC, &GPIO_InitStruct);



    /* USART3 DMA Init */

    /* USART3_RX Init */

    hdma_usart3_rx.Instance = DMA1_Stream1;

    hdma_usart3_rx.Init.Channel = DMA_CHANNEL_4;

    hdma_usart3_rx.Init.Direction = DMA_PERIPH_TO_MEMORY;

    hdma_usart3_rx.Init.PeriphInc = DMA_PINC_DISABLE;

    hdma_usart3_rx.Init.MemInc = DMA_MINC_ENABLE;

    hdma_usart3_rx.Init.PeriphDataAlignment = DMA_PDATAALIGN_BYTE;

    hdma_usart3_rx.Init.MemDataAlignment = DMA_MDATAALIGN_BYTE;

    hdma_usart3_rx.Init.Mode = DMA_NORMAL;

    hdma_usart3_rx.Init.Priority = DMA_PRIORITY_LOW;

    hdma_usart3_rx.Init.FIFOMode = DMA_FIFOMODE_DISABLE;

    if (HAL_DMA_Init(&hdma_usart3_rx) != HAL_OK)

    {

      Error_Handler();

    }



    __HAL_LINKDMA(uartHandle,hdmarx,hdma_usart3_rx);



    /* USART3_TX Init */

    hdma_usart3_tx.Instance = DMA1_Stream3;

    hdma_usart3_tx.Init.Channel = DMA_CHANNEL_4;

    hdma_usart3_tx.Init.Direction = DMA_MEMORY_TO_PERIPH;

    hdma_usart3_tx.Init.PeriphInc = DMA_PINC_DISABLE;

    hdma_usart3_tx.Init.MemInc = DMA_MINC_ENABLE;

    hdma_usart3_tx.Init.PeriphDataAlignment = DMA_PDATAALIGN_BYTE;

    hdma_usart3_tx.Init.MemDataAlignment = DMA_MDATAALIGN_BYTE;

    hdma_usart3_tx.Init.Mode = DMA_NORMAL;

    hdma_usart3_tx.Init.Priority = DMA_PRIORITY_LOW;

    hdma_usart3_tx.Init.FIFOMode = DMA_FIFOMODE_DISABLE;

    if (HAL_DMA_Init(&hdma_usart3_tx) != HAL_OK)

    {

      Error_Handler();

    }



    __HAL_LINKDMA(uartHandle,hdmatx,hdma_usart3_tx);



    /* USART3 interrupt Init */

    HAL_NVIC_SetPriority(USART3_IRQn, 0, 0);

    HAL_NVIC_EnableIRQ(USART3_IRQn);

  /* USER CODE BEGIN USART3_MspInit 1 */



  /* USER CODE END USART3_MspInit 1 */

  }

  else if(uartHandle->Instance==USART6)

  {

  /* USER CODE BEGIN USART6_MspInit 0 */



  /* USER CODE END USART6_MspInit 0 */

    /* USART6 clock enable */

    __HAL_RCC_USART6_CLK_ENABLE();



    __HAL_RCC_GPIOC_CLK_ENABLE();

    /**USART6 GPIO Configuration

    PC6     ------> USART6_TX

    PC7     ------> USART6_RX

    */

    GPIO_InitStruct.Pin = GPIO_PIN_6|GPIO_PIN_7;

    GPIO_InitStruct.Mode = GPIO_MODE_AF_PP;

    GPIO_InitStruct.Pull = GPIO_NOPULL;

    GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_VERY_HIGH;

    GPIO_InitStruct.Alternate = GPIO_AF8_USART6;

    HAL_GPIO_Init(GPIOC, &GPIO_InitStruct);



    /* USART6 interrupt Init */

    HAL_NVIC_SetPriority(USART6_IRQn, 0, 0);

    HAL_NVIC_EnableIRQ(USART6_IRQn);

  /* USER CODE BEGIN USART6_MspInit 1 */



  /* USER CODE END USART6_MspInit 1 */

  }

}



void HAL_UART_MspDeInit(UART_HandleTypeDef* uartHandle)

{



  if(uartHandle->Instance==USART3)

  {

  /* USER CODE BEGIN USART3_MspDeInit 0 */



  /* USER CODE END USART3_MspDeInit 0 */

    /* Peripheral clock disable */

    __HAL_RCC_USART3_CLK_DISABLE();



    /**USART3 GPIO Configuration

    PC10     ------> USART3_TX

    PC11     ------> USART3_RX

    */

    HAL_GPIO_DeInit(GPIOC, GPIO_PIN_10|GPIO_PIN_11);



    /* USART3 DMA DeInit */

    HAL_DMA_DeInit(uartHandle->hdmarx);

    HAL_DMA_DeInit(uartHandle->hdmatx);



    /* USART3 interrupt Deinit */

    HAL_NVIC_DisableIRQ(USART3_IRQn);

  /* USER CODE BEGIN USART3_MspDeInit 1 */



  /* USER CODE END USART3_MspDeInit 1 */

  }

  else if(uartHandle->Instance==USART6)

  {

  /* USER CODE BEGIN USART6_MspDeInit 0 */



  /* USER CODE END USART6_MspDeInit 0 */

    /* Peripheral clock disable */

    __HAL_RCC_USART6_CLK_DISABLE();



    /**USART6 GPIO Configuration

    PC6     ------> USART6_TX

    PC7     ------> USART6_RX

    */

    HAL_GPIO_DeInit(GPIOC, GPIO_PIN_6|GPIO_PIN_7);



    /* USART6 interrupt Deinit */

    HAL_NVIC_DisableIRQ(USART6_IRQn);

  /* USER CODE BEGIN USART6_MspDeInit 1 */



  /* USER CODE END USART6_MspDeInit 1 */

  }

}



/* USER CODE BEGIN 1 */



/**

  * @brief  直接将雷达原始数据转发给主控

  * @param  data: 指向要发送的数据缓冲区

  * @param  length: 数据长度

  * @retval HAL状态

  */

HAL_StatusTypeDef Radar_Data_Forward(uint8_t *data, uint16_t length)

{

    // 直接通过USART3将原始数据发送给主控，不进行任何解析

    return HAL_UART_Transmit(&huart3, data, length, 1000);

}



/**

  * @brief  将雷达原始数据以数组形式发送给上位机（通过蓝牙）

  * @param  data: 指向要发送的数据缓冲区

  * @param  length: 数据长度

  * @retval HAL状态

  */

HAL_StatusTypeDef Radar_Data_SendToPC(uint8_t *data, uint16_t length)

{

    uint16_t i;

    char hex_str[5];  // 用于存储十六进制字符串 "0xXX,"

    

    // 发送数组开始标记

    HAL_UART_Transmit(&huart3, (uint8_t*)"[", 1, 100);

    

    // 发送每个字节的十六进制表示

    for(i = 0; i < length; i++)

    {

        // 将字节转换为十六进制字符串

        sprintf(hex_str, "0x%02X", data[i]);

        

        // 发送十六进制字符串

        HAL_UART_Transmit(&huart3, (uint8_t*)hex_str, strlen(hex_str), 100);

        

        // 如果不是最后一个元素，发送逗号和空格

        if(i < length - 1)

        {

            HAL_UART_Transmit(&huart3, (uint8_t*)", ", 2, 100);

        }

    }

    

    // 发送数组结束标记和换行符

    HAL_UART_Transmit(&huart3, (uint8_t*)"]\r\n", 3, 100);

    

    return HAL_OK;

}



/* USER CODE END 1 */

