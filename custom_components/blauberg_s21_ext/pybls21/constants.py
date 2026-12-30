# Coils
CL_POWER              = 0
CL_Boost_MODE         = 3
CL_BoostSWITCH_CTRL   = 13
CL_RESET_FILTER_TIMER = 17
CL_RESET_ALARM        = 18
CL_TIMER              = 1  # main timer status
CL_WEEK               = 2  # schedule mode status

# Holding registers
HR_MaxSPEED_MODE     = 1
HR_SPEED_MODE        = 2
HR_MinSPEED          = 3  # lowest percentage the fans may run at
HR_MaxSPEED          = 4  # highest percentage the fans may run at
HR_SuSPEED1          = 7  # supply %, speed 1; extract follows, then speeds 2-5
HR_ManualSPEED       = 17
HR_OPERATION_MODE    = 43
HR_SetTEMP           = 44
HR_BYPASS_ROTOR_TYPE = 57
HR_BYPASS_ROTOR_MODE = 74

# Input registers
IR_CurTEMP_SuAirIn   = 1  # outdoor air entering the unit, before pre-heating
IR_CurTEMP_SuAirOut  = 2  # supply air at the unit outlet, on its way to the rooms
IR_CurTEMP_ExAirIn   = 3  # extract air from the rooms, at the unit inlet
IR_CurTEMP_ExAirOut  = 4  # exhaust air leaving the unit for outside
IR_CurRH_Int         = 10
IR_CurSuAirFLOW      = 19 # supply air flow rate, m3/h
IR_CurExAirFLOW      = 20 # extract air flow rate, m3/h
IR_CurSuPRESS        = 21 # pressure in the supply air duct, Pa
IR_CurExPRESS        = 22 # pressure in the extract air duct, Pa
IR_SuRPM             = 23
IR_ExRPM             = 24
IR_CurTIMER_TIME     = 25 # countdown of main timer (25 is minutes and seconds)
IR_CurTIMER_TIME_HRS = 26 # countdown of main timer (26 is hours)
IR_CurFILTER_TIMER_HM = 27 # filter countdown remainder, high byte hours, low byte minutes
IR_CurFILTER_TIMER   = 28 # whole days until the filter needs cleaning
IR_TotalWorkTIME_HM  = 29 # total working time, high byte hours, low byte minutes
IR_TotalWorkTIME_DAYS = 30 # total working time, whole days
IR_StateFILTER       = 31 # filter status, see FILTER_STATES
IR_CurWeekSpeed      = 32 # speed from current timeframe of schedule mode
IR_VerMAIN_FMW_start = 34
IR_VerMAIN_FMW_end   = 36
IR_DeviceTYPE        = 37
IR_ALARM             = 38 # alarm status, see ALARM_STATES
IR_StatusBpsRotor    = 51 # current bypass / rotor status
IR_CurSuFanSpeed     = 52 # supply fan output, percent
IR_CurExFanSpeed     = 53 # extract fan output, percent

# Highest input register the unit is polled for. Registers 39-50 are not
# documented and read as zero, but the unit answers for the whole span, so a
# single request still covers everything up to IR_CurExFanSpeed.
IR_HIGHEST_POLLED    = IR_CurExFanSpeed
