// Coefficienti e limiti del gioco (RNF-6.3).
// HP_PER_CFU e MINUTES_PER_HP devono restare uguali a backend/app/config.py
export const GAME = {
  HP_PER_CFU: 10,
  MINUTES_PER_HP: 60,

  CFU: { min: 1, max: 30 },                                  // RF-2.3
  VOTO: { min: 18, max: 30 },                                // RF-2.8

  STUDIO: { predefinito: 25, min: 15, max: 60, passo: 5 },   // RF-4.2, RF-4.3
  PAUSA: { predefinito: 5, min: 5, max: 30, passo: 5 },      // RF-4.2, RF-4.4
}