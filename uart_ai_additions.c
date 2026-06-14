/*
 * ============================================================
 *  UART + AI Integration additions for main.c
 *  Add these sections to your existing main_wow.c
 * ============================================================
 *
 *  How it works:
 *  1. ATmega sends temperature string "T:27.3\n" via UART
 *  2. PC Python script receives it, runs SVM model
 *  3. Python sends back prediction "0/1/2/3\n"
 *  4. ATmega reads prediction and shows AI diagnosis on LCD
 *
 *  In Proteus: add COMPIM component and connect to ATmega
 *  RXD (PD0) and TXD (PD1) — BUT we moved LCD to PORTC
 *  so UART pins are free!
 * ============================================================
 */

/* ============================================================
 *  UART REGISTER DEFINITIONS
 *  Add these near your other register definitions
 * ============================================================
 */
#define UBRRL    *((volatile u8*)0x29)
#define UBRRH    *((volatile u8*)0x40)
#define UCSRA    *((volatile u8*)0x2B)
#define UCSRB    *((volatile u8*)0x2A)
#define UCSRC    *((volatile u8*)0x40)
#define UDR      *((volatile u8*)0x2C)

#define RXEN     4
#define TXEN     3
#define UCSZ0    1
#define UCSZ1    2
#define UDRE     5
#define RXC      7
#define URSEL    7

/* ============================================================
 *  UART DRIVER
 * ============================================================
 */

/*
 * UART init at 9600 baud, 16MHz
 * UBRR = (F_CPU / (16 * BAUD)) - 1 = (16000000 / 144000) - 1 = 103
 */
static void uart_init(void)
{
    UBRRH = 0;
    UBRRL = 103;

    /* Enable transmitter and receiver */
    UCSRB = (1 << RXEN) | (1 << TXEN);

    /* 8-bit data, 1 stop bit, no parity */
    UCSRC = (1 << URSEL) | (1 << UCSZ1) | (1 << UCSZ0);
}

static void uart_send_char(u8 data)
{
    /* Wait until transmit buffer is empty */
    while (!(UCSRA & (1 << UDRE)));
    UDR = data;
}

static void uart_send_string(const char *str)
{
    while (*str)
        uart_send_char((u8)(*str++));
}

static u8 uart_data_available(void)
{
    return (UCSRA & (1 << RXC));
}

static u8 uart_receive(void)
{
    while (!(UCSRA & (1 << RXC)));
    return UDR;
}

/* ============================================================
 *  AI PREDICTION LABELS
 * ============================================================
 */
#define AI_NORMAL      0
#define AI_MONITOR     1
#define AI_FEVER       2
#define AI_HIGH_FEVER  3

static const char *ai_labels[] = {
    "AI: NORMAL  ",
    "AI: MONITOR ",
    "AI: FEVER!  ",
    "AI: HI FEVR!"
};

/* ============================================================
 *  SEND TEMPERATURE TO PC AND GET AI PREDICTION
 * ============================================================
 */
static u8 ai_get_prediction(s16 temp_tenth)
{
    char buf[16];
    u8   pred    = AI_NORMAL;
    u8   rx_char = 0;
    u8   timeout = 50;   /* max wait cycles */

    /* Send temperature: "T:27.3\n" */
    int t_int  = temp_tenth / 10;
    int t_frac = temp_tenth % 10;
    snprintf(buf, sizeof(buf), "T:%d.%d\n", t_int, t_frac);
    uart_send_string(buf);

    /* Wait for prediction from PC */
    while (timeout--)
    {
        if (uart_data_available())
        {
            rx_char = uart_receive();
            if (rx_char >= '0' && rx_char <= '3')
            {
                pred = rx_char - '0';
                break;
            }
        }
        _delay_ms(10);
    }

    return pred;
}

/* ============================================================
 *  UPDATED display_normal — now shows AI prediction
 *
 *  LCD layout:
 *  Line 1: Temp: 27.3 C  =
 *  Line 2: AI: NORMAL  31%
 * ============================================================
 */
static void display_normal_ai(s16 temp_tenth, u8 fan_duty,
                               char trend, u8 duty_pct, u8 ai_pred)
{
    char line1[17];
    char line2[17];

    int t_int  = temp_tenth / 10;
    int t_frac = temp_tenth % 10;

    snprintf(line1, sizeof(line1), "Temp:%3d.%d C  %c", t_int, t_frac, trend);
    snprintf(line2, sizeof(line2), "%s%3d%%", ai_labels[ai_pred], duty_pct);

    lcd_set_cursor(0, 0);
    lcd_print(line1);
    lcd_set_cursor(1, 0);
    lcd_print(line2);
}

/* ============================================================
 *  HOW TO INTEGRATE INTO YOUR MAIN LOOP
 *
 *  1. Add uart_init() in main() after lcd_init()
 *
 *  2. Add these variables at top of main():
 *       u8 ai_pred = AI_NORMAL;
 *
 *  3. Inside the Timer polling block, after reading temp:
 *       ai_pred = ai_get_prediction(temp_tenth);
 *
 *  4. Replace display_normal() call with:
 *       display_normal_ai(temp_tenth, fan_duty, trend, duty_pct, ai_pred);
 *
 * ============================================================
 */

/* ============================================================
 *  PROTEUS SETUP STEPS
 * ============================================================
 *
 *  1. Add COMPIM component to Proteus schematic
 *  2. Connect COMPIM TXD → ATmega RXD (PD0)
 *  3. Connect COMPIM RXD → ATmega TXD (PD1)
 *  4. Double-click COMPIM → set baud rate 9600
 *  5. Note the virtual COM port number (e.g. COM3)
 *  6. Run serial_bridge.py on PC with matching COM port
 *  7. Run Proteus simulation
 *  8. Watch AI predictions appear on LCD!
 * ============================================================
 */
