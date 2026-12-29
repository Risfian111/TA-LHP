// Emulator uji INA226 (ATmega328P 16 MHz). BUKAN bagian sistem BTMS: hanya menggantikan chip INA226 yang tidak ada di library Proteus.
// Slave I2C 0x40. Nilai register 0x01 dan 0x02 diambil dari plant_table.h (hasil simulasi analog Proteus), satu baris tiap 250 ms sejak reset.
#include <avr/io.h>
#include <avr/interrupt.h>
#include "plant_table.h"

static volatile uint16_t step;
static uint8_t scn;
static volatile uint8_t ptr, n, hi;
static volatile uint16_t cfg = 0x4127, out;

ISR(TIMER1_COMPA_vect) { if (step < N_STEP - 1) step++; }

static uint16_t reg16(uint8_t r) {
  switch (r) {
    case 0x00: return cfg;
    case 0x01: return (uint16_t)pgm_read_word(&TAB[scn][step].shunt);   // 2,5 uV per hitungan, bertanda
    case 0x02: return pgm_read_word(&TAB[scn][step].bus);               // 1,25 mV per hitungan
    case 0xFE: return 0x5449;                                           // ID pabrikan
    case 0xFF: return 0x2260;                                           // ID die
    default:   return 0;                                                // register kalibrasi tidak diisi firmware, jadi arus dan daya = 0
  }
}

ISR(TWI_vect) {
  switch (TWSR & 0xF8) {
    case 0x60: case 0x68: n = 0; break;                                 // alamat sendiri, tulis
    case 0x80:
      if (n == 0) ptr = TWDR;
      else if (n == 1) hi = TWDR;
      else if (n == 2 && ptr == 0) cfg = ((uint16_t)hi << 8) | TWDR;
      n++; break;
    case 0xA8: case 0xB0: out = reg16(ptr); TWDR = out >> 8; n = 1; break;   // alamat sendiri, baca: byte atas dahulu
    case 0xB8: TWDR = n == 1 ? (uint8_t)out : 0xFF; n++; break;
    default: break;                                                     // STOP, start ulang, NACK terakhir
  }
  TWCR = _BV(TWINT) | _BV(TWEA) | _BV(TWEN) | _BV(TWIE);
}

int main(void) {
  PORTB = _BV(PB0); for (volatile uint8_t i = 0; i < 50; i++) {}        // PB0 = pemilih skenario: terbuka 0, ke ground 1
  scn = (PINB & _BV(PB0)) ? 0 : 1;
  OCR1A = 15624; TCCR1B = _BV(WGM12) | _BV(CS12); TIMSK1 = _BV(OCIE1A); // 16 MHz / 256 / 15625 = 4 Hz
  TWAR = 0x40 << 1; TWCR = _BV(TWEA) | _BV(TWEN) | _BV(TWIE) | _BV(TWINT);
  sei();
  for (;;) {}
}
