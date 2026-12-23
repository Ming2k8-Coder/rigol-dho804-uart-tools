#!/system/bin/sh
# Runs on Rigol DHO804: maps RECORD keys when com.rigol.scope is NOT in foreground:
#   KEY_RECORD_PLAY    (0x07) -> HOME + all LEDs off
#   KEY_RECORD_BACK    (0x06) -> RECENTS (KEYCODE_APP_SWITCH = 187)
#   KEY_RECORD_FORWARD (0x08) -> BACK    (KEYCODE_BACK = 4)

logcat -c
idx=0
b1=""
b2=""

logcat -s WATCHDOG | while IFS= read -r line; do
    case "$line" in
        *"UART READ C "*)
            val="${line##*UART READ C }"
            if [ "$val" = "fa" ]; then
                idx=1
                continue
            fi
            if [ "$idx" -eq 1 ]; then
                b1="$val"
                idx=2
                continue
            fi
            if [ "$idx" -eq 2 ]; then
                b2="$val"
                idx=3
                case "$b2" in
                    7|6|8|14|13)
                        if ! dumpsys window windows | grep -q "mCurrentFocus.*com.rigol.scope"; then
                            case "$b2" in
                                7|14)
                                    am start -a android.intent.action.MAIN -c android.intent.category.HOME >/dev/null 2>&1
                                    printf '\xfa\x01\x00\x0b\xaf\xfa\x02\x00\x16\xaf\xfa\x03\x00\x1d\xaf' > /dev/ttyS0
                                    ;;
                                6)
                                    input keyevent 187
                                    ;;
                                8)
                                    input keyevent 4
                                    ;;
                                13)
                                    input keyevent 26
                                    ;;
                            esac
                        fi
                        ;;
                esac
                continue
            fi
            idx=0
            ;;
    esac
done
