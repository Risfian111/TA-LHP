// Emulator uji MCP2515 + penerima (ATmega644P 16 MHz). BUKAN bagian sistem BTMS: menggantikan MCP2515, bus CAN, ESP32-S3 dan Nextion
// yang tidak ada di library Proteus.
// Bagian 1: slave SPI yang menjawab perintah MCP2515 yang dipakai firmware Mega (reset, baca, tulis, ubah bit, RTS TXB0). Lapisan fisik
//           CAN tidak disimulasikan; frame dianggap terkirim dan di-ACK setelah 0,5 ms (panjang frame 8 byte pada 250 kbit/s).
// Bagian 2: frame didekode dengan measurement.h milik firmware ESP32 REV8 tanpa perubahan, lalu dicetak:
//           USART0 57600 = nilai yang pada sistem asli dikirim lewat MQTT; USART1 9600 = perintah layar Nextion.
#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/pgmspace.h>
#include <stdio.h>
#include <util/atomic.h>
#include "measurement.h"

// ---------------------------------------------------------------- bagian 1: register dan SPI
static volatile uint8_t reg[128], nb, cmd, adr, mask_;
struct Raw { uint8_t b[13]; };                                            // TXB0SIDH .. TXB0D7
static volatile Raw fifo[16];
static volatile uint8_t head, tail, lost;
static volatile uint32_t ms_;

static inline void put(uint8_t a, uint8_t v) {
  a &= 0x7F; if (a == 0x0E) return;                                       // CANSTAT hanya baca
  reg[a] = v; if (a == 0x0F) reg[0x0E] = v & 0xE0;                        // mode mengikuti permintaan REQOP
}
ISR(PCINT1_vect) { nb = 0; }                                              // setiap tepi CS memulai transaksi baru
ISR(SPI_STC_vect) {
  uint8_t d = SPDR, o = 0;
  if (nb == 0) {
    cmd = d;
    if (d == 0xC0) { for (uint8_t i = 0; i < 128; i++) reg[i] = 0; reg[0x0E] = 0x80; reg[0x0F] = 0x87; }
    else if (d == 0x81) { reg[0x30] |= 0x08; TCNT0 = 0; TIFR0 = _BV(OCF0A); TCCR0B = _BV(CS01) | _BV(CS00); }   // RTS TXB0
  } else if (nb == 1) { adr = d; if (cmd == 0x03) o = reg[adr++ & 0x7F]; }
  else if (cmd == 0x03) o = reg[adr++ & 0x7F];
  else if (cmd == 0x02) put(adr++, d);
  else if (cmd == 0x05) { if (nb == 2) mask_ = d; else put(adr, (reg[adr & 0x7F] & ~mask_) | (d & mask_)); }
  SPDR = o; if (nb < 255) nb++;
}
ISR(TIMER0_COMPA_vect, ISR_NOBLOCK) {                                     // frame selesai di bus; SPI boleh menyela
  TCCR0B = 0;
  uint8_t h = (head + 1) & 15;
  if (h == tail) lost++;
  else { for (uint8_t i = 0; i < 13; i++) fifo[head].b[i] = reg[0x31 + i]; head = h; }
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { reg[0x2C] |= 0x04; reg[0x30] &= ~0x08; }
}
ISR(TIMER2_COMPA_vect) { ms_++; }
static uint32_t millis() { uint32_t v; ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { v = ms_; } return v; }

// ---------------------------------------------------------------- keluaran
static void tx0(char c) { while (!(UCSR0A & _BV(UDRE0))) {} UDR0 = c; }
static void tx1(char c) { while (!(UCSR1A & _BV(UDRE1))) {} UDR1 = c; }
static void p0(const char *s) { while (*s) tx0(*s++); }
static void p0f(PGM_P s) { char c; while ((c = pgm_read_byte(s++))) tx0(c); }
static void num(PGM_P name, bool ok, float v, uint8_t nd) {               // "nama":nilai atau null
  char t[20]; tx0(','); tx0('"'); p0f(name); p0f(PSTR("\":"));
  if (!ok) { p0f(PSTR("null")); return; }
  float k = 1; for (uint8_t i = 0; i < nd; i++) k *= 10;
  int32_t q = int32_t(v * k + (v < 0 ? -0.5f : 0.5f)); uint32_t a = q < 0 ? -q : q, m = uint32_t(k);
  if (q < 0) tx0('-');
  snprintf_P(t, sizeof t, PSTR("%lu"), (unsigned long)(a / m)); p0(t);
  if (nd) { tx0('.'); for (uint32_t r = a % m; nd--; r %= m) { m /= 10; tx0('0' + r / m); } }       // printf avr-libc tidak mengenal lebar "*"
}

// ---------------------------------------------------------------- bagian 2: siklus penerima, urutan kerja sama dengan firmware ESP32 REV8
static Telemetry pending = {};
static bool haveSequence = false, snapshotQueued = false;

static void nextionCommand(const char *s) { while (*s) tx1(*s++); for (uint8_t i = 0; i < 3; i++) tx1(char(0xFF)); }
static int32_t roundDivide(int32_t v, int32_t d) { return v >= 0 ? (v + d / 2) / d : (v - d / 2) / d; }
static void drawAmp(bool jk, int32_t ca) {
  char value[20] = "--", s[98];
  if (ca >= 0) snprintf_P(value, sizeof value, PSTR("%ld.%02ld"), (long)(ca / 100), (long)(ca % 100));
  snprintf_P(s, sizeof s, PSTR("xstr %d,269,342,114,%d,4391,65535,1,1,1,\"%s\""), jk ? 417 : 41, ca < 0 ? 0 : 1, value);
  nextionCommand(s);
}
static void deliver(const Telemetry &t) {
  char s[64]; uint32_t sum = 0;
  snprintf_P(s, sizeof s, PSTR("{\"seq\":%u,\"uptime_ms\":%lu,\"can_rx_mask\":%u"), t.seq, (unsigned long)t.timestampMs, t.rxMask); p0(s);
  p0f(PSTR(",\"can_current_out_of_range\":")); p0f(t.overflow ? PSTR("true") : PSTR("false"));
  p0f(PSTR(",\"ina_pack_valid\":")); p0f(t.validInaPack ? PSTR("true") : PSTR("false"));
  num(PSTR("pack_voltage_v"), t.validVoltage, t.packVoltageV, 3); num(PSTR("pack_current_a"), t.validInaPack, t.packCurrentA, 3); num(PSTR("pack_power_w"), t.validInaPack, t.packPowerW, 0);
  num(PSTR("shunt_voltage_mv"), t.validInaShunt, t.shuntVoltageMv, 2); num(PSTR("ina_current_raw_a"), t.rawValid, t.rawA, 4); num(PSTR("ina_current_compensated_a"), t.estimateValid, t.estimateA, 4);
  num(PSTR("bms_current_a"), t.validBmsCurrent, t.bmsMa / 1000.0f, 3);
  p0f(PSTR(",\"alarm_bits\":")); if (t.validAlarm) { snprintf_P(s, sizeof s, PSTR("%lu"), (unsigned long)t.alarmBits); p0(s); } else p0f(PSTR("null"));
  p0f(PSTR(",\"cell_mv\":["));
  for (uint8_t i = 0; i < 6; i++) { if (i) tx0(','); if (t.cellMask & (1U << i)) { snprintf_P(s, sizeof s, PSTR("%u"), t.cellMv[i]); p0(s); sum += t.cellMv[i]; } else p0f(PSTR("null")); }
  tx0(']'); num(PSTR("total_cell_voltage"), t.cellMask == 0x3F, sum / 1000.0f, 3); snprintf_P(s, sizeof s, PSTR(",\"frames_lost\":%u}\r\n"), lost); p0(s);
  // Layar asli hanya menerima halaman yang sedang dibuka; di sini kedua halaman dikirim tiap siklus agar dapat diperiksa.
  for (uint8_t i = 0; i < 6; i++) { snprintf_P(s, sizeof s, PSTR("page_voltage.voltage0%u.val=%ld"), i + 1, (long)((t.cellMask & (1U << i)) ? roundDivide(t.cellMv[i], 10) : -9999)); nextionCommand(s); }
  drawAmp(false, displayCentiAmp(t, false)); drawAmp(true, displayCentiAmp(t, true)); tx1('\r'); tx1('\n');
}
static void closeCycle() {
  if (!haveSequence || snapshotQueued || !pending.rxMask) return;
  pending.connected = true; pending.busOffKnown = true; finalizeMeasurement(pending); deliver(pending); snapshotQueued = true;
}
static void processCAN(const CanFrame &frame) {
  const uint8_t seq = frame.data[sequenceIndex(frame.can_id)];
  if (haveSequence && seq != pending.seq) closeCycle();
  if (!haveSequence || seq != pending.seq) { pending = Telemetry{}; pending.seq = seq; pending.timestampMs = millis(); haveSequence = true; snapshotQueued = false; }
  if (snapshotQueued || !decodeFrame(pending, frame)) return;
  if ((pending.rxMask & LEGACY_MASK) == LEGACY_MASK) closeCycle();
}

int main() {
  DDRB = _BV(PB6); PORTB = _BV(PB4); PCMSK1 = _BV(PCINT12); PCICR = _BV(PCIE1);
  reg[0x0E] = 0x80; reg[0x0F] = 0x87; SPDR = 0; SPCR = _BV(SPE) | _BV(SPIE);                    // slave, mode 0
  OCR0A = 124; TCCR0A = _BV(WGM01); TIMSK0 = _BV(OCIE0A);                                        // 0,5 ms, dijalankan oleh RTS
  OCR2A = 249; TCCR2A = _BV(WGM21); TCCR2B = _BV(CS22); TIMSK2 = _BV(OCIE2A);                    // 1 ms
  UBRR0 = 34; UCSR0A = _BV(U2X0); UCSR0C = _BV(UCSZ01) | _BV(UCSZ00); UCSR0B = _BV(TXEN0);       // 57600
  UBRR1 = 103; UCSR1C = _BV(UCSZ11) | _BV(UCSZ10); UCSR1B = _BV(TXEN1);                          // 9600
  sei();
  for (;;) {
    if (tail == head) continue;
    CanFrame f; const volatile Raw &r = fifo[tail];
    f.can_id = (uint16_t(r.b[0]) << 3) | (r.b[1] >> 5); f.can_dlc = r.b[4] & 0x0F; for (uint8_t i = 0; i < 8; i++) f.data[i] = r.b[5 + i];
    tail = (tail + 1) & 15;
    if (f.can_dlc == 8 && f.can_id >= 0x100 && f.can_id <= 0x10A) processCAN(f);
  }
}
