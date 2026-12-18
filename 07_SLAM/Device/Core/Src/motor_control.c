/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file    motor_control.c
  * @brief   电机控制函数实现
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
#include "motor_control.h"

/* USER CODE BEGIN 0 */

/* USER CODE END 0 */

/* USER CODE BEGIN 1 */

/**
 * @brief 设置电机速度
 * @param motor: 电机编号 (1=电机A, 2=电机B)
 * @param speed: 速度值 (-1000到1000，负值表示反转)
 */
 
 #include "main.h"
#include "adc.h"
#include "i2c.h"
#include "tim.h"
#include "usart.h"
#include "gpio.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include "motor_control.h"
#include "wirless.h"
#include "encoder.h"
#include "pid.h"
#include <math.h>
#include <string.h>



//此函数调用时，将使得小车向前运动，以占空比400 ，速度为20左右  应用pid调控
//同时发出相应的pid调控信息
void Motormove(void)
{

// 变量定义区
  int motor1_speed = 400;
  int motor2_speed = 400;
  
  uint8_t key_last = 1;
  // PID相关变量
  PID_t pidA;
  PID_t pidB;
  float target_speedA = 20.0f; // 初始目标速度
  float target_speedB = 20.0f; // 初始目标速度
  PID_Init(&pidA, 0.73f, 0.007f, 0.0f, 1000.0f, 0.0f); // 这里的参数请根据实际调试
  PID_Init(&pidB, 0.75f, 0.007f, 0.0f, 1000.0f, 0.0f); // 这里的参数请根据实际调试
  
  
  
  //1111
   set_motor_speed(1, motor1_speed);
   set_motor_speed(2, motor2_speed);
   //yanhsi
   HAL_Delay(100);
   
   while(1)
   {
   
    // 读取编码器计数值
    int32_t encoderA_value = EncoderA_GetCount();  // 电机A编码器计数
    int32_t encoderB_value = EncoderB_GetCount();  // 电机B编码器计数
    // 读取编码器速度（圈/秒）
    double speedA = EncoderA_GetSpeed();
    double speedB = EncoderB_GetSpeed();
	
	
	
	
	 set_motor_speed(1,400);  //此处有一定问题
	 set_motor_speed(2,400);  //此处有一定问题
	
	
	float pid_out1 = PID_Incremental_Calc(&pidA, target_speedA, (float)speedA);
	float pid_out2 = PID_Incremental_Calc(&pidB, target_speedB, (float)speedB);
	
	
	//测试用
	//float error = target_speedB - speedB ; 
	
    motor1_speed += (int)pid_out1;
	
	
    if (pid_out1 > 1000) 
	{pid_out1 = 1000;}
    if (pid_out1 < 0) 
	{pid_out1 = 0;}
	
	motor2_speed += (int)pid_out2;
	
	if (pid_out2 > 1000) 
	{pid_out2 = 1000;}
    if (pid_out2 < 0) 
	{pid_out2 = 0;}
	
	
   set_motor_speed(1, motor1_speed);
    set_motor_speed(2, motor2_speed);
	
	HAL_Delay(100);
    extern UART_HandleTypeDef huart3;
    char buf[128];
    snprintf(buf, sizeof(buf), "%ld,%ld,%.3f,%.3f\n", motor1_speed, motor2_speed, speedA, speedB);
    Wirless_SendString(&huart3, buf);
   
   
   
   
   }



}





//假自动避障

void fakemove(void)
{
		//向前走   L
	motorStraight(400,24.0f);
	HAL_Delay(2800);
	//向左转
	motorTurnLeft();
	HAL_Delay(350);
	//向前走       S
	motorStraight(400,24.0f);
	HAL_Delay(1800);
	//向左转
	motorTurnLeft();
	HAL_Delay(380);
	//向前走       L
	motorStraight(400,24.0f);  
	HAL_Delay(3500);
	//右转
	motorTurnRight();
	HAL_Delay(300);
	//向前走        S
	motorStraight(400,24.0f);
	HAL_Delay(1600);
	//右转
	motorTurnRight();
	HAL_Delay(380);
	//向前走
	motorStraight(400,24.0f);
	HAL_Delay(2800);
	//向左转
	motorTurnLeft();
	HAL_Delay(380);
	//向前走        S
	motorStraight(400,24.0f);
	HAL_Delay(1800);
	
	motorA_stop();








}




 
 
 
 
 
void set_motor_speed(uint8_t motor, int16_t speed)
{
    // 限制速度范围
    if (speed > 1000) speed = 1000;
    if (speed < -1000) speed = -1000;
    
    if (motor == 1) // 电机A (PA6, PA7)
    {
        if (speed < 0) // 正转
        {
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_1, -speed);  // PA6 PWM
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_2, 0);      // PA7 低电平
        }
        else if (speed > 0) // 反转
        {
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_1, 0);      // PA6 低电平
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_2, speed); // PA7 PWM
        }
        else // 停止
        {
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_1, 0);
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_2, 0);
        }
    }
    else if (motor == 2) // 电机B (PB0, PB1)
    {
        if (speed > 0) // 正转
        {
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_3, speed);  // PB0 PWM
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_4, 0);      // PB1 低电平
        }
        else if (speed < 0) // 反转
        {
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_3, 0);      // PB0 低电平
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_4, -speed); // PB1 PWM
        }
        else // 停止
        {
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_3, 0);
            __HAL_TIM_SET_COMPARE(&htim3, TIM_CHANNEL_4, 0);
        }
    }
}

/**
 * @brief 电机正转
 * @param motor: 电机编号 (1=电机A, 2=电机B)
 */
void motor_forward(uint8_t motor)
{
    set_motor_speed(motor, 500); // 默认50%速度正转
}

/**
 * @brief 电机反转
 * @param motor: 电机编号 (1=电机A, 2=电机B)
 */
void motor_backward(uint8_t motor)
{
    set_motor_speed(motor, -500); // 默认50%速度反转
}

/**
 * @brief 电机停止
 * @param motor: 电机编号 (1=电机A, 2=电机B)
 */
void motor_stop(uint8_t motor)
{
    set_motor_speed(motor, 0);
}

/**
 * @brief 设置电机A速度
 * @param speed: 速度值 (-1000到1000)
 */
void set_motorA_speed(int16_t speed)
{
    set_motor_speed(1, speed);
}

/**
 * @brief 设置电机B速度
 * @param speed: 速度值 (-1000到1000)
 */
void set_motorB_speed(int16_t speed)
{
    set_motor_speed(2, speed);
}

/**
 * @brief 电机A正转
 */
void motorA_forward(void)
{
    set_motor_speed(1, 500);
}

/**
 * @brief 电机A反转
 */
void motorA_backward(void)
{
    set_motor_speed(1, -500);
}

/**
 * @brief 电机A停止
 */
void motorA_stop(void)
{
    set_motor_speed(1, 0);
}
/**
 * @brief 电机AB停止
 */
void motorAB_stop(void)
{
    set_motor_speed(1, 0);
	set_motor_speed(2, 0);
}

/**
 * @brief 电机B正转
 */
void motorB_forward(void)
{
    set_motor_speed(2, 500);
}

/**
 * @brief 电机B反转
 */
void motorB_backward(void)
{
    set_motor_speed(2, -500);
}

/**
 * @brief 电机B停止
 */
void motorB_stop(void)
{
    set_motor_speed(2, 0);
}

/**
 * @brief 直线前进
 * @param speed: 速度值 (-1000到1000，负值表示后退)
 */















void motorStraight(int16_t speed,float target_speed)
{
    // 同时设置两个电机以相同速度运动
    motorAmove(speed, target_speed);  // 电机A
    motorBmove(speed, target_speed);  // 电机B
}

/**
 * @brief 倒车
 * @param speed: 速度值 (-1000到1000，负值表示后退)
	规定倒车的速度也为正
 */
void motorReverse(int16_t speed,float target_speed)
{
    // 同时设置两个电机以相同速度运动
    motorAmove(-speed, target_speed);  // 电机A
    motorBmove(-speed, target_speed);  // 电机B
}

/**
 * @brief 左转
 * @param time: 转向时间 (毫秒)
 */
void motorTurnLeft()
{
    // 左转：电机A后退，电机B前进
	motorAmove(-440, 24.0f);  // 电机A 
	motorBmove(350,18.0f);  // 电机B 
    
    // 延时指定时间
//    HAL_Delay(time);
    
    // 转向完成后停止
//    motor_stop(1);
//    motor_stop(2);
}

/**
 * @brief 右转
 * @param time: 转向时间 (毫秒)
 */
void motorTurnRight()
{
    // 右转：电机A前进，电机B后退
   motorAmove(350, 18.0f);  // 电机A 
   motorBmove(-440,24.0f);  // 电机B 
    
    // 延时指定时间
//    HAL_Delay(time);
    
    // 转向完成后停止
//    motor_stop(1);
//    motor_stop(2);
}





void motorAmove(int16_t speed1,float target_speed)
{
	set_motor_speed(1, speed1);
  // 读取编码器计数值
	//int32_t encoderA_value = EncoderA_GetCount();  // 电机A编码器计数
	double speedA = EncoderA_GetSpeed();
	set_motor_speed(1,300);//风筝
	
	PID_t pidA;
	float target_speedA = target_speed +3.0f; // 初始目标速度，需要根据实际情况调节*****
	PID_Init(&pidA, 1.3f, 0.13f, 0.0f, 1000.0f, -1000.0f);
	
	float pid_out1 = PID_Incremental_Calc(&pidA, target_speedA, (float)speedA);
	speed1 += (int)pid_out1;
	if (pid_out1 > 1000) 
	{pid_out1 = 1000;}
    if (pid_out1 < -1000) 
	{pid_out1 = -1000;}
	set_motor_speed(1, speed1 + 26);

}

void motorBmove (int16_t speed2,float target_speed)
{
	set_motor_speed(2, speed2);
  // 读取编码器计数值
	//int32_t encoderB_value = EncoderB_GetCount();  // 电机B编码器计数
	double speedB = EncoderB_GetSpeed();
	set_motor_speed(2,400);//风筝
	
	PID_t pidB;
	float target_speedB = target_speed - 0.5f ; // 初始目标速度，需要根据实际情况调节*****
	PID_Init(&pidB, 1.2f, 0.13f, 0.0f, 1000.0f, -1000.0f);
	
	float pid_out2 = PID_Incremental_Calc(&pidB, target_speedB, (float)speedB);
	speed2 += (int)pid_out2;
	if (pid_out2 > 1000) 
	{pid_out2 = 1000;}
    if (pid_out2 < -1000) 
	{pid_out2 = -1000;}
	set_motor_speed(2, speed2 );

}


/**
 * @brief 通过线速度和角速度控制小车运动（差速驱动模型）
 * @param linear_velocity: 线速度 (cm/s)，正值前进，负值后退
 * @param angular_velocity: 角速度 (度/秒)，正值逆时针旋转（左转），负值顺时针旋转（右转）
 * @note 该函数需要在主循环中持续调用以维持运动控制
 * 
 * 差速驱动模型说明：
 * - 轮距（WHEEL_BASE）：两轮中心之间的距离
 * - 左轮速度 = 线速度 - (角速度 × 轮距/2)
 * - 右轮速度 = 线速度 + (角速度 × 轮距/2)
 */
void motorVelocityControl(float linear_velocity, float angular_velocity)
{
    // 小车参数配置（需根据实际小车尺寸调整）
    const float WHEEL_BASE = 18.0f;  // 轮距，单位：厘米（两轮中心距离）
    const float SPEED_TO_PWM = 16.7f; // 速度到PWM的转换系数，需根据实际调试
    
    // 将角速度从度/秒转换为弧度/秒
    float angular_velocity_rad = angular_velocity * 3.14159f / 180.0f;
    
    // 根据差速驱动模型计算左右轮目标速度
    float left_wheel_velocity = linear_velocity - (angular_velocity_rad * WHEEL_BASE / 2.0f);
    float right_wheel_velocity = linear_velocity + (angular_velocity_rad * WHEEL_BASE / 2.0f);
    
    // 计算初始PWM值（粗调）
    int16_t left_pwm = (int16_t)(left_wheel_velocity * SPEED_TO_PWM);
    int16_t right_pwm = (int16_t)(right_wheel_velocity * SPEED_TO_PWM);
    
    // 限制PWM范围
    if (left_pwm > 1000) left_pwm = 1000;
    if (left_pwm < -1000) left_pwm = -1000;
    if (right_pwm > 1000) right_pwm = 1000;
    if (right_pwm < -1000) right_pwm = -1000;
    
    // 设置初始速度
    set_motor_speed(1, left_pwm);
    set_motor_speed(2, right_pwm);
    
    // 读取当前编码器速度
    double speedA = EncoderA_GetSpeed();
    double speedB = EncoderB_GetSpeed();
    
    // PID控制器
    static PID_t pidA, pidB;
    static uint8_t pid_initialized = 0;
    
    // 初始化PID（仅第一次调用时）
    if (!pid_initialized) {
        PID_Init(&pidA, 1.3f, 0.13f, 0.0f, 1000.0f, -1000.0f);
        PID_Init(&pidB, 1.2f, 0.13f, 0.0f, 1000.0f, -1000.0f);
        pid_initialized = 1;
    }
    
    // PID计算
    float pid_out_left = PID_Incremental_Calc(&pidA, left_wheel_velocity, (float)speedA);
    float pid_out_right = PID_Incremental_Calc(&pidB, right_wheel_velocity, (float)speedB);
    
    // 应用PID输出
    left_pwm += (int16_t)pid_out_left;
    right_pwm += (int16_t)pid_out_right;
    
    // 再次限制PWM范围
    if (left_pwm > 1000) left_pwm = 1000;
    if (left_pwm < -1000) left_pwm = -1000;
    if (right_pwm > 1000) right_pwm = 1000;
    if (right_pwm < -1000) right_pwm = -1000;
    
    // 设置最终速度
    set_motor_speed(1, left_pwm);
    set_motor_speed(2, right_pwm);
}


/**
 * @brief 线速度和角速度控制的简化版本（适合在循环中调用）
 * @param linear_velocity: 线速度 (cm/s)
 * @param angular_velocity: 角速度 (度/秒)
 * @note 不包含PID控制，仅做速度映射，适合快速响应的场景
 */
void motorVelocityControl_Simple(float linear_velocity, float angular_velocity)
{
    // 小车参数配置
    const float WHEEL_BASE = 18.0f;  // 轮距（厘米）
    const float SPEED_TO_PWM = 16.7f; // 速度到PWM转换系数
    
    // 将角速度从度/秒转换为弧度/秒
    float angular_velocity_rad = angular_velocity * 3.14159f / 180.0f;
    
    // 计算左右轮目标速度
    float left_wheel_velocity = linear_velocity - (angular_velocity_rad * WHEEL_BASE / 2.0f);
    float right_wheel_velocity = linear_velocity + (angular_velocity_rad * WHEEL_BASE / 2.0f);
    
    // 转换为PWM值
    int16_t left_pwm = (int16_t)(left_wheel_velocity * SPEED_TO_PWM);
    int16_t right_pwm = (int16_t)(right_wheel_velocity * SPEED_TO_PWM);
    
    // 限制PWM范围
    if (left_pwm > 1000) left_pwm = 1000;
    if (left_pwm < -1000) left_pwm = -1000;
    if (right_pwm > 1000) right_pwm = 1000;
    if (right_pwm < -1000) right_pwm = -1000;
    
    // 直接设置速度
    set_motor_speed(1, left_pwm);
    set_motor_speed(2, right_pwm);
}


/**
 * @brief 自定义位置式PID控制器结构体
 */
typedef struct {
    // PID参数
    float kp;              // 比例系数
    float ki;              // 积分系数
    float kd;              // 微分系数
    
    // PID状态变量
    float error;           // 当前误差
    float last_error;      // 上次误差
    float integral;        // 积分累积
    float derivative;      // 微分项
    
    // 限幅参数
    float integral_max;    // 积分限幅
    float output_max;      // 输出最大值
    float output_min;      // 输出最小值
    
    // 输出
    float output;          // PID输出
} VelocityPID_t;

/**
 * @brief 初始化位置式PID控制器
 */
void VelocityPID_Init(VelocityPID_t *pid, float kp, float ki, float kd, 
                      float integral_max, float output_max, float output_min)
{
    pid->kp = kp;
    pid->ki = ki;
    pid->kd = kd;
    
    pid->error = 0.0f;
    pid->last_error = 0.0f;
    pid->integral = 0.0f;
    pid->derivative = 0.0f;
    
    pid->integral_max = integral_max;
    pid->output_max = output_max;
    pid->output_min = output_min;
    
    pid->output = 0.0f;
}

/**
 * @brief 位置式PID计算
 * @param pid: PID控制器指针
 * @param target: 目标值（目标转速）
 * @param actual: 实际值（实际转速）
 * @param dt: 时间间隔（秒）
 * @return PID输出值（PWM增量）
 * 
 * 控制逻辑：
 * - 如果 actual < target（实际速度偏低）→ 输出为正 → 增加PWM
 * - 如果 actual > target（实际速度偏高）→ 输出为负 → 减少PWM
 */
float VelocityPID_Calculate(VelocityPID_t *pid, float target, float actual, float dt)
{
    // ========== 1. 计算速度误差 ==========
    // error > 0：实际速度低于目标，需要加速（增加PWM）
    // error < 0：实际速度高于目标，需要减速（减少PWM）
    pid->error = target - actual;
    
    // ========== 2. 比例项（P）：立即响应当前误差 ==========
    // 误差越大，调整越大
    float p_term = pid->kp * pid->error;
    
    // ========== 3. 积分项（I）：消除长期累积误差 ==========
    // 使用梯形积分法，更精确
    pid->integral += (pid->error + pid->last_error) * 0.5f * dt;
    
    // 积分限幅，防止积分饱和
    if (pid->integral > pid->integral_max) {
        pid->integral = pid->integral_max;
    } else if (pid->integral < -pid->integral_max) {
        pid->integral = -pid->integral_max;
    }
    
    float i_term = pid->ki * pid->integral;
    
    // ========== 4. 微分项（D）：预测趋势，抑制超调 ==========
    if (dt > 0.0001f) {
        // 计算误差变化率
        float raw_derivative = (pid->error - pid->last_error) / dt;
        
        // 一阶低通滤波，减少编码器噪声影响
        const float alpha = 0.1f; // 滤波系数，越小滤波越强
        pid->derivative = alpha * raw_derivative + (1.0f - alpha) * pid->derivative;
    }
    
    float d_term = pid->kd * pid->derivative;
    
    // ========== 5. PID总输出 ==========
    pid->output = p_term + i_term + d_term;
    
    // ========== 6. 输出限幅 ==========
    if (pid->output > pid->output_max) {
        pid->output = pid->output_max;
    } else if (pid->output < pid->output_min) {
        pid->output = pid->output_min;
    }
    
    // ========== 7. 更新历史误差 ==========
    pid->last_error = pid->error;
    
    return pid->output;
}

/**
 * @brief 重置PID控制器
 */
void VelocityPID_Reset(VelocityPID_t *pid)
{
    pid->error = 0.0f;
    pid->last_error = 0.0f;
    pid->integral = 0.0f;
    pid->derivative = 0.0f;
    pid->output = 0.0f;
}


/**
 * @brief 改进的线速度和角速度控制算法（全新独立PID实现）
 * @param linear_velocity: 线速度 (cm/s)，正值前进，负值后退
 * @param angular_velocity: 角速度 (度/秒)，正值逆时针（左转），负值顺时针（右转）
 * @note 该函数使用全新的位置式PID闭环控制，需要在循环中定期调用（建议10-50ms周期）
 * 
 * 算法特点：
 * 1. 差速驱动模型计算左右轮目标速度
 * 2. 编码器反馈实际速度（圈/秒）
 * 3. 全新的位置式PID控制器，带积分限幅和微分滤波
 * 4. 前馈+反馈控制架构
 * 5. 速度死区处理，避免低速抖动
 * 6. PWM输出平滑限幅，防止突变
 * 7. 自动克服静摩擦力
 */
void motorVelocityControl_PID(float linear_velocity, float angular_velocity)
{
    // ==================== 参数配置区 ====================
    
    // 小车机械参数
    const float WHEEL_BASE = 18.0f;              // 轮距（厘米）
    const float WHEEL_DIAMETER = 6.5f;           // 车轮直径（厘米）
    const float WHEEL_CIRCUMFERENCE = WHEEL_DIAMETER * 3.14159265f; // 车轮周长
    
    // 控制参数
    const float VELOCITY_DEADZONE = 1.0f;        // 速度死区（cm/s）
    const int16_t PWM_MAX_CHANGE = 250;          // PWM单次最大变化量
    const int16_t PWM_MIN_THRESHOLD = 100;        // PWM最小启动阈值（克服静摩擦）
    const float SPEED_TO_PWM_FEEDFORWARD = 20.0f; // 前馈系数（PWM/圈每秒）
    
    // 左轮PID参数（根据实际调试）
    const float LEFT_KP = 35.0f;      // 比例系数：快速响应
    const float LEFT_KI = 0.0f;       // 积分系数：不考虑累计误差
    const float LEFT_KD = 5.0f;       // 微分系数：抑制超调
    const float LEFT_INTEGRAL_MAX = 0.0f; // 积分限幅
    
    // 右轮PID参数（略高补偿电机差异）
    const float RIGHT_KP = 30.0f;
    const float RIGHT_KI = 0.0f;
    const float RIGHT_KD = 5.0f;
    const float RIGHT_INTEGRAL_MAX = 0.0f;
    
    // ==================== 静态变量区 ====================
    static VelocityPID_t pid_left;               // 左轮PID控制器
    static VelocityPID_t pid_right;              // 右轮PID控制器
    static uint8_t pid_initialized = 0;          // 初始化标志
    static uint32_t last_pid_time = 0;           // 上次PID执行时间（ms）
    static int16_t last_left_pwm = 0;            // 上次左轮PWM
    static int16_t last_right_pwm = 0;           // 上次右轮PWM
    static int32_t last_count_left = 0;          // 上次左轮编码器计数值
    static int32_t last_count_right = 0;         // 上次右轮编码器计数值
		static float feedforward_left = 0;
    static float feedforward_right = 0;
    
    // PID执行周期控制（100ms）
    const uint32_t PID_INTERVAL_MS = 100;        // PID执行间隔100ms
    
    // 编码器参数（与encoder.c保持一致）
    const float ENCODER_PULSE_PER_TURN = 390.0f; // 输出轴一圈脉冲数（13*30）
    
    // ==================== 初始化 ====================
    if (!pid_initialized) {
        // 初始化左轮PID
        VelocityPID_Init(&pid_left, LEFT_KP, LEFT_KI, LEFT_KD, 
                        LEFT_INTEGRAL_MAX, 1000.0f, -1000.0f);
        
        // 初始化右轮PID
        VelocityPID_Init(&pid_right, RIGHT_KP, RIGHT_KI, RIGHT_KD, 
                        RIGHT_INTEGRAL_MAX, 1000.0f, -1000.0f);
        
        // 初始化编码器计数值
        last_count_left = EncoderA_GetCount();
        last_count_right = EncoderB_GetCount();
        
        pid_initialized = 1;
        last_pid_time = HAL_GetTick();
    }
    
    // ==================== 时间检查：只有超过100ms才执行PID ====================
    uint32_t current_time = HAL_GetTick();
    uint32_t time_elapsed = current_time - last_pid_time;
    
    // 如果时间未到100ms，直接返回，不执行PID
    if (time_elapsed < PID_INTERVAL_MS) {
        return;
    }
    
    // 计算实际时间间隔（秒）
    float dt = time_elapsed / 1000.0f;
    
    // 防止异常值
    if (dt > 1.0f) {
        dt = 0.1f; // 默认100ms
    }
    
    // 更新上次执行时间
    last_pid_time = current_time;
    
    // ==================== 速度死区处理 ====================
    if (fabs(linear_velocity) < VELOCITY_DEADZONE && 
        fabs(angular_velocity) < VELOCITY_DEADZONE) {
        // 停止电机
        set_motor_speed(1, 0);
        set_motor_speed(2, 0);
        
        // 重置状态
        last_left_pwm = 0;
        last_right_pwm = 0;
        VelocityPID_Reset(&pid_left);
        VelocityPID_Reset(&pid_right);
        
        return;
    }
    
    // ==================== 差速驱动模型 ====================
    // 将角速度从度/秒转换为弧度/秒
		angular_velocity *= 1.2;
    float angular_velocity_rad = angular_velocity * 3.14159265f / 180.0f;
    
    // 计算左右轮目标线速度（cm/s）
    float target_left_velocity_cms = linear_velocity - (angular_velocity_rad * WHEEL_BASE / 2.0f);
    float target_right_velocity_cms = linear_velocity + (angular_velocity_rad * WHEEL_BASE / 2.0f);
    
    // 转换为目标转速（圈/秒）- 与编码器单位一致
    float target_left_rps = target_left_velocity_cms / WHEEL_CIRCUMFERENCE;
    float target_right_rps = target_right_velocity_cms / WHEEL_CIRCUMFERENCE;
    
    // ==================== 读取编码器反馈并计算速度 ====================
    // 读取当前编码器计数值
    int32_t current_count_left = EncoderA_GetCount();
    int32_t current_count_right = EncoderB_GetCount();
		if(current_count_left<0||current_count_right<0){
			Encoder_Reset();
			return;
		}
    
    // 计算计数差值
    int32_t diff_left = current_count_left - last_count_left;
    int32_t diff_right = current_count_right - last_count_right;
    
    // 处理定时器溢出（32位计数器）
    if (diff_left > 0x7FFFFFFF) {
        diff_left -= 0xFFFFFFFF;
    } else if (diff_left < (int32_t)0x80000000) {
        diff_left += 0xFFFFFFFF;
    }
    
    if (diff_right > 0x7FFFFFFF) {
        diff_right -= 0xFFFFFFFF;
    } else if (diff_right < (int32_t)0x80000000) {
        diff_right += 0xFFFFFFFF;
    }
    
    // 计算转速（圈/秒）
    float turns_left = (float)diff_left / ENCODER_PULSE_PER_TURN;
    float turns_right = (float)diff_right / ENCODER_PULSE_PER_TURN;
    float actual_left_rps = turns_left / dt;   // 左轮实际转速（圈/秒）
    float actual_right_rps = turns_right / dt;  // 右轮实际转速（圈/秒）
    
    // 更新上次计数值
    last_count_left = current_count_left;
    last_count_right = current_count_right;

uint8_t time_str[20];
        //sprintf(time_str, "[%f %f]", actual_left_rps*WHEEL_CIRCUMFERENCE, actual_right_rps*WHEEL_CIRCUMFERENCE); 
//          Wirless_SendString(&huart3, time_str);
            //HAL_UART_Transmit(&huart3, time_str, sizeof(time_str), 100);
    
    // ==================== 前馈控制（粗调） ====================
    // 根据目标转速直接计算基准PWM，提供快速响应
    
    
    // ==================== PID反馈控制（精调） ====================
    // PID根据编码器反馈计算速度误差补偿
    // 如果实际速度 < 目标速度 → PID输出为正 → 增加PWM
    // 如果实际速度 > 目标速度 → PID输出为负 → 减少PWM
    float pid_left_correction = VelocityPID_Calculate(&pid_left, target_left_rps, 
                                                       actual_left_rps, dt);
    float pid_right_correction = VelocityPID_Calculate(&pid_right, target_right_rps, 
                                                        actual_right_rps, dt);
		
		//sprintf(time_str, "[%f %f]", pid_left_correction, pid_right_correction); 
//          Wirless_SendString(&huart3, time_str);
            //HAL_UART_Transmit(&huart3, time_str, sizeof(time_str), 100);
    
    // ==================== 前馈+反馈融合 ====================
    // 最终PWM = 基准PWM（前馈） + 误差补偿（PID反馈）
    int16_t left_pwm = (int16_t)(feedforward_left + pid_left_correction);
    int16_t right_pwm = (int16_t)(feedforward_right + pid_right_correction);
    
    // ==================== 控制逻辑说明 ====================
    // 举例：目标转速10圈/秒，实际转速8圈/秒（慢了）
    // 1. 前馈：10 × 20 = 200 PWM（基准值）
    // 2. 误差：10 - 8 = 2（速度不足）
    // 3. PID计算：输出正值，比如 +50
    // 4. 最终PWM：200 + 50 = 250（提高占空比）
    //
    // 举例：目标转速10圈/秒，实际转速12圈/秒（快了）
    // 1. 前馈：10 × 20 = 200 PWM（基准值）
    // 2. 误差：10 - 12 = -2（速度过快）
    // 3. PID计算：输出负值，比如 -50
    // 4. 最终PWM：200 - 50 = 150（降低占空比）
    
    // ==================== 克服静摩擦力 ====================
    // 当目标速度不为0但PWM太小时，给予最小启动PWM
    if (target_left_rps != 0.0f) {
        if (left_pwm > 0 && left_pwm < PWM_MIN_THRESHOLD) {
            left_pwm = PWM_MIN_THRESHOLD;
        } else if (left_pwm < 0 && left_pwm > -PWM_MIN_THRESHOLD) {
            left_pwm = -PWM_MIN_THRESHOLD;
        }
    }
    
    if (target_right_rps != 0.0f) {
        if (right_pwm > 0 && right_pwm < PWM_MIN_THRESHOLD) {
            right_pwm = PWM_MIN_THRESHOLD;
        } else if (right_pwm < 0 && right_pwm > -PWM_MIN_THRESHOLD) {
            right_pwm = -PWM_MIN_THRESHOLD;
        }
    }
    
    // ==================== PWM变化率限制 ====================
    // 限制PWM变化速度，使运动更平滑
    int16_t left_change = left_pwm - last_left_pwm;
    int16_t right_change = right_pwm - last_right_pwm;
    
    if (left_change > PWM_MAX_CHANGE) {
        left_pwm = last_left_pwm + PWM_MAX_CHANGE;
    } else if (left_change < -PWM_MAX_CHANGE) {
        left_pwm = last_left_pwm - PWM_MAX_CHANGE;
    }
    
    if (right_change > PWM_MAX_CHANGE) {
        right_pwm = last_right_pwm + PWM_MAX_CHANGE;
    } else if (right_change < -PWM_MAX_CHANGE) {
        right_pwm = last_right_pwm - PWM_MAX_CHANGE;
    }
    
    // ==================== PWM最终限幅 ====================
    if (left_pwm > 1000) left_pwm = 1000;
    if (left_pwm < -1000) left_pwm = -1000;
    if (right_pwm > 1000) right_pwm = 1000;
    if (right_pwm < -1000) right_pwm = -1000;
    
    // ==================== 输出到电机 ====================
    set_motor_speed(1, left_pwm);   // 左轮（电机A）
    set_motor_speed(2, right_pwm);  // 右轮（电机B）
    
    // ==================== 保存当前PWM ====================
    last_left_pwm = left_pwm;
    last_right_pwm = right_pwm;
		feedforward_left = left_pwm;
		feedforward_right = right_pwm;
		//sprintf(time_str, "[%d %d]", left_pwm, right_pwm); 
//          Wirless_SendString(&huart3, time_str);
            //HAL_UART_Transmit(&huart3, time_str, sizeof(time_str), 100);
		
		
    
    // ==================== 调试输出（可选） ====================
    // 如果需要查看控制过程，取消下面的注释
    /*
    #ifdef DEBUG_PID_CONTROL
    static uint32_t debug_counter = 0;
    if (++debug_counter >= 10) {  // 每10次输出一次，避免刷屏
        debug_counter = 0;
        extern UART_HandleTypeDef huart3;
        char debug_buf[200];
        
        // 输出格式：目标速度 | 实际速度 | 速度误差 | PWM值
        snprintf(debug_buf, sizeof(debug_buf), 
                 "L: 目标%.2f 实际%.2f 误差%.2f PWM%d | R: 目标%.2f 实际%.2f 误差%.2f PWM%d\r\n",
                 target_left_rps, actual_left_rps, pid_left.error, left_pwm,
                 target_right_rps, actual_right_rps, pid_right.error, right_pwm);
        
        HAL_UART_Transmit(&huart3, (uint8_t*)debug_buf, strlen(debug_buf), 100);
        
        // 输出说明：
        // - 误差为正：实际速度低，正在加速（增加PWM）
        // - 误差为负：实际速度高，正在减速（降低PWM）
        // - 误差接近0：速度稳定在目标值
    }
    #endif
    */
}



















/* USER CODE END 1 */ 

