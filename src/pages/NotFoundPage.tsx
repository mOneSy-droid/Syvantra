/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldAlert, ArrowLeft } from 'lucide-react';

export const NotFoundPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="flex flex-col items-center justify-center py-20 text-center space-y-6">
      
      {/* 404 Shield Icon */}
      <div className="p-4 bg-error/10 border border-error/30 rounded-full animate-bounce">
        <ShieldAlert className="h-16 w-16 text-error" />
      </div>

      <div className="space-y-2 max-w-md">
        <h1 className="text-4xl font-display font-black uppercase text-txt-main tracking-wider">
          ALOAQA UZILDI [404]
        </h1>
        <p className="text-xs font-mono text-error uppercase tracking-widest">
          XATOLIK: SIZ QIDIRGAN SAHIFA PLATFORMADA TOPIKMADI
        </p>
        <p className="text-sm text-txt-muted leading-relaxed font-sans pt-2">
          Siz kiritgan URL manzil noto'g'ri bo'lishi yoki sahifa boshqa joyga ko'chirilgan bo'lishi mumkin. Quyidagi tugma orqali profilingizga qayting.
        </p>
      </div>

      <button
        onClick={() => navigate('/')}
        className="py-2.5 px-6 bg-neon-accent text-bg-main font-display font-black uppercase tracking-wider transition-all hover:scale-[1.02] flex items-center gap-2 cursor-pointer shadow-[0_0_12px_rgba(0,255,252,0.15)]"
      >
        <ArrowLeft className="h-4 w-4" /> PROFILDAGI BOSH SAHIFAGA QAYTISH
      </button>

    </div>
  );
};
export default NotFoundPage;
