/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useLanguage } from '../context/LanguageContext';
import { ShieldAlert, ArrowLeft } from 'lucide-react';

export const NotFoundPage: React.FC = () => {
  const navigate = useNavigate();
  const { t } = useLanguage();

  return (
    <div className="flex flex-col items-center justify-center py-20 text-center space-y-6">
      
      {/* 404 Shield Icon */}
      <div className="p-4 bg-error/10 border border-error/30 rounded-full animate-bounce">
        <ShieldAlert className="h-16 w-16 text-error" />
      </div>

      <div className="space-y-2 max-w-md">
        <h1 className="text-4xl font-display font-black uppercase text-txt-main tracking-wider">
          {t('notFound.heading')}
        </h1>
        <p className="text-xs font-mono text-error uppercase tracking-widest">
          {t('notFound.subheading')}
        </p>
        <p className="text-sm text-txt-muted leading-relaxed font-sans pt-2">
          {t('notFound.body')}
        </p>
      </div>

      <button
        onClick={() => navigate('/')}
        className="py-2.5 px-6 bg-neon-accent text-bg-main font-display font-black uppercase tracking-wider transition-all hover:scale-[1.02] flex items-center gap-2 cursor-pointer shadow-[0_0_12px_rgba(139,92,246,0.15)]"
      >
        <ArrowLeft className="h-4 w-4" /> {t('notFound.backButton')}
      </button>

    </div>
  );
};
export default NotFoundPage;
