# Syvantra - Professional Esports Platform Frontend

Syvantra is a high-tech, high-performance esports platform dashboard designed in a modern, dark, sharp "ESL/FACEIT" style.

## 🚀 Texnik Xususiyatlari & Imkoniyatlari
- **Dark/Light Theme**: CSS custom properties orqali tezkor (150-200ms smooth transition) rang almashishi, `localStorage` xotirasi bilan hamnafas.
- **Matchmaking Queue**: Global navbat terminali (Simulation) va maxsus "MATCH READY" (O'yin topildi) interaktiv FACEIT-style modali.
- **Global Leaderboard**: O'yinchilarning ELO reytingi, joriy foydalanuvchini ajratib ko'rsatuvchi vizual jadval.
- **Profil va Statistikalar**: Foydalanuvchining darajasi (Level progress), Trust Score holati va batafsil o'yin ko'rsatkichlari.
- **Klan, Turnir va Jonli Efir**: Chempionatlar ro'yxati, klanlar ma'lumotlari va jonli spectating sahifasi.

---

## 🛠️ Loyihani Ishga Tushirish

Loyihani mahalliy kompyuteringizda ishga tushirish uchun quyidagi buyruqlarni bajaring:

1. **Kutubxonalarni o'rnatish**:
   ```bash
   npm install
   ```

2. **Dasturni rivojlantirish (dev) rejimida yoqish**:
   ```bash
   npm run dev
   ```
   Dastur avtomatik ravishde `http://localhost:3000` portida ishga tushadi.

3. **Ishlab chiqarish (production) versiyasini yig'ish**:
   ```bash
   npm run build
   ```

---

## 🔌 API Qatlamini Real Backendga O'tkazish (Mock-to-Real API Integration)

Hozirda barcha soxta ma'lumotlar va so'rovlar markazlashgan `/src/api/client.ts` faylida to'plangan. Real backend ulash juda oson:

1. **Base URL manzilini sozlang**:
   Mahalliy `.env` faylingizda `VITE_API_BASE_URL` o'zgaruvchisini backend manzili bilan o'zgartiring:
   ```env
   VITE_API_BASE_URL=http://localhost:8000/api/v1
   ```

2. **`/src/api/client.ts` faylidagi funksiyalarni bog'lang**:
   Har bir API funksiyasi yonida joylashgan kommentariyaga ko'ra, mock javobni qaytaruvchi qatorlarni komentariyaga olib, real `request<T>()` fetch chaqiruvini faollashtiring.
   
   *Masalan, `getMe()` funksiyasini real qilish:*
   ```typescript
   // Eski kod:
   // const token = getAuthToken(); ... return currentMockMe;
   
   // Yangi kod (aktivlashtiring):
   export async function getMe(): Promise<UserProfile> {
     return await request<UserProfile>('/auth/me');
   }
   ```
   Ushbu uslub orqali JWT tokenlar avtomatik boshqariladi va `401 Unauthorized` holati yuz berganda foydalanuvchi tizimdan avtomatik chiqarib yuboriladi.
