// Emulator uji JK BMS (ATmega328P 16 MHz). BUKAN bagian sistem BTMS dan bukan perangkat lunak JK BMS: hanya menjawab Modbus RTU
// seperti yang diminta firmware Mega. Alamat 0x01, fungsi 0x03, 115200 8N1. Register: 0x1200 sel 1-6 (mV), 0x1298 arus int32 (mA,
// discharge negatif), 0x12A0 alarm uint32. Nilai dari plant_table.h, satu baris tiap 250 ms sejak reset. PD2 = arah RS485 (DE dan RE).
#include <avr/io.h>
#include <avr/interrupt.h>
#include <util/atomic.h>
#include "plant_table.h"

static volatile uint16_t step;
static volatile uint8_t buf[8], n, idle;
static uint8_t scn;

ISR(TIMER1_COMPA_vect) { if (step < N_STEP - 1) step++; }
ISR(TIMER0_COMPA_vect) { if (idle < 255) idle++; }                       // 1 ms
ISR(USART_RX_vect) { uint8_t c = UDR0; if (idle > 4) n = 0; idle = 0; if (n < 8) buf[n++] = c; }   // jeda > 4 ms = permintaan baru

static uint16_t crc(const uint8_t *p, uint8_t len) {
  uint16_t c = 0xFFFF;
  while (len--) { c ^= *p++; for (uint8_t i = 0; i < 8; i++) c = (c & 1) ? (c >> 1) ^ 0xA001 : c >> 1; }
  return c;
}

static uint16_t reg16(uint16_t a, uint16_t k) {
  const struct Row *r = &TAB[scn][k];
  if (a >= 0x1200 && a < 0x1206) return pgm_read_word(&r->cell[a - 0x1200]);
  uint32_t i = pgm_read_dword(&r->jk_ma);
  if (a == 0x1298) return i >> 16;
  if (a == 0x1299) return (uint16_t)i;
  if (a == 0x12A1) return pgm_read_word(&r->alarm);
  return 0;
}

static void send(const uint8_t *p, uint8_t len) {
  PORTD |= _BV(PD2); UCSR0A |= _BV(TXC0);
  while (len--) { while (!(UCSR0A & _BV(UDRE0))) {} UCSR0A |= _BV(TXC0); UDR0 = *p++; }
  while (!(UCSR0A & _BV(TXC0))) {}
  PORTD &= ~_BV(PD2);
}

int main(void) {
  DDRD = _BV(PD2) | _BV(PD1); PORTD = _BV(PD1); PORTB = _BV(PB0); for (volatile uint8_t i = 0; i < 50; i++) {}
  scn = (PINB & _BV(PB0)) ? 0 : 1;
  OCR1A = 15624; TCCR1B = _BV(WGM12) | _BV(CS12); TIMSK1 = _BV(OCIE1A);
  OCR0A = 249; TCCR0A = _BV(WGM01); TCCR0B = _BV(CS01) | _BV(CS00); TIMSK0 = _BV(OCIE0A);
  UBRR0 = 16; UCSR0A = _BV(U2X0); UCSR0C = _BV(UCSZ01) | _BV(UCSZ00); UCSR0B = _BV(RXEN0) | _BV(TXEN0) | _BV(RXCIE0);
  sei();
  for (;;) {
    if (n < 8 || idle < 2) continue;                                      // jawaban paling cepat 2 ms setelah byte terakhir
    uint8_t q[8], a[37], m; ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { for (uint8_t i = 0; i < 8; i++) q[i] = buf[i]; n = 0; }
    uint16_t c = crc(q, 6);
    if (q[0] != 0x01 || q[6] != (uint8_t)c || q[7] != (uint8_t)(c >> 8)) continue;    // alamat lain atau CRC salah: diam
    uint16_t reg = ((uint16_t)q[2] << 8) | q[3]; uint8_t cnt = q[5];
    a[0] = 0x01;
    if (q[1] != 0x03 || q[4] || !cnt || cnt > 16) { a[1] = q[1] | 0x80; a[2] = 0x02; m = 3; }
    else {
      uint16_t k; ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { k = step; }         // satu jawaban = satu baris tabel
      a[1] = 0x03; a[2] = 2 * cnt; m = 3;
      for (uint8_t i = 0; i < cnt; i++) { uint16_t v = reg16(reg + i, k); a[m++] = v >> 8; a[m++] = (uint8_t)v; }
    }
    c = crc(a, m); a[m++] = (uint8_t)c; a[m++] = c >> 8; send(a, m);
  }
}
