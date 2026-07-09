/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { getSkinCatalog, getMySkinSelections, setSkinSelection, updateProfile } from '../api/client';
import { WeaponSkin, UserSkinSelection } from '../types';
import { Skeleton } from '../components/Skeleton';
import { Palette, Lock, Server, Check, Save } from 'lucide-react';

const WEAPON_LABELS: Record<string, string> = {
  weapon_ak47: 'AK-47',
  weapon_awp: 'AWP',
  weapon_m4a1_silencer: 'M4A1-S',
  weapon_deagle: 'Desert Eagle',
  weapon_glock: 'Glock-18',
};

export const SkinsPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { addToast } = useToast();

  const [catalog, setCatalog] = useState<WeaponSkin[]>([]);
  const [selections, setSelections] = useState<UserSkinSelection[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [pickingWeapon, setPickingWeapon] = useState<string | null>(null);
  const [steamIdInput, setSteamIdInput] = useState<string>('');
  const [savingSteamId, setSavingSteamId] = useState<boolean>(false);

  const isPremium = !!user?.isPremium;

  useEffect(() => {
    const load = async () => {
      try {
        const catalogData = await getSkinCatalog();
        setCatalog(catalogData);
        if (isPremium && user?.steamId) {
          const mine = await getMySkinSelections();
          setSelections(mine);
        }
      } catch (err: any) {
        addToast(err.message || "Skinlar ro'yxatini yuklab bo'lmadi.", 'error');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [isPremium, user?.steamId, addToast]);

  const handleSaveSteamId = async () => {
    if (!/^\d{15,20}$/.test(steamIdInput.trim())) {
      addToast("SteamID64 noto'g'ri formatda — faqat raqamlardan iborat bo'lishi kerak.", 'error');
      return;
    }
    setSavingSteamId(true);
    try {
      await updateProfile({ steamId: steamIdInput.trim() });
      await refreshUser();
      addToast('Steam ID saqlandi!', 'success');
    } catch (err: any) {
      addToast(err.message || "Steam ID saqlashda xatolik yuz berdi.", 'error');
    } finally {
      setSavingSteamId(false);
    }
  };

  const handlePickSkin = async (weaponClassname: string, skin: WeaponSkin) => {
    setPickingWeapon(weaponClassname);
    try {
      const updated = await setSkinSelection(weaponClassname, skin.id);
      setSelections((prev) => [...prev.filter((s) => s.weaponClassname !== weaponClassname), updated]);
      addToast(`${skin.name} tanlandi!`, 'success', 3000);
    } catch (err: any) {
      addToast(err.message || 'Skin tanlashda xatolik yuz berdi.', 'error');
    } finally {
      setPickingWeapon(null);
    }
  };

  const weaponGroups: string[] = Array.from(new Set(catalog.map((s) => s.weaponClassname)));
  const selectionFor = (weapon: string) => selections.find((s) => s.weaponClassname === weapon);

  return (
    <div className="space-y-6">
      <div className="border-b border-border-custom pb-4">
        <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main flex items-center gap-3">
          <Palette className="h-7 w-7 text-neon-accent" /> Skinchanger
        </h1>
        <p className="text-xs font-mono text-txt-muted uppercase tracking-widest">
          Faqat sizning serveringizda ishlaydi — mijoz fayllariga tegmaydi, VAC xavfsiz
        </p>
      </div>

      {!isPremium ? (
        <div className="bg-bg-card border border-border-custom p-10 text-center angled-both max-w-lg mx-auto space-y-4">
          <div className="w-16 h-16 bg-neon-accent/5 border border-neon-accent/20 rounded-full flex items-center justify-center mx-auto text-neon-accent">
            <Lock className="h-8 w-8" />
          </div>
          <h3 className="text-base font-display font-black uppercase tracking-wider text-txt-main">
            Faqat Premium foydalanuvchilar uchun
          </h3>
          <p className="text-xs text-txt-muted font-sans leading-relaxed">
            Skinchanger funksiyasidan foydalanish uchun Premium obunaga ega bo'lishingiz kerak.
          </p>
        </div>
      ) : loading ? (
        <Skeleton type="card" count={3} />
      ) : !user?.steamId ? (
        <div className="bg-bg-card border border-border-custom p-8 angled-top-right max-w-lg space-y-4">
          <div className="flex items-center gap-3">
            <Server className="h-6 w-6 text-neon-accent" />
            <h3 className="text-sm font-display font-black uppercase tracking-wider text-txt-main">
              Avval Steam ID'ingizni bog'lang
            </h3>
          </div>
          <p className="text-xs text-txt-muted font-sans leading-relaxed">
            Serveringiz sizni aniqlashi uchun SteamID64'ingizni kiriting (17 xonali raqam).
          </p>
          <div className="flex gap-3">
            <input
              type="text"
              value={steamIdInput}
              onChange={(e) => setSteamIdInput(e.target.value)}
              placeholder="76561198000000000"
              className="flex-1 bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2.5 px-4 text-sm text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
            />
            <button
              onClick={handleSaveSteamId}
              disabled={savingSteamId}
              className="px-5 py-2.5 bg-neon-accent text-bg-main font-display font-black uppercase tracking-wider text-xs rounded-sm hover:scale-[1.02] active:scale-[0.98] disabled:opacity-50 transition-all flex items-center gap-2 cursor-pointer"
            >
              <Save className="h-4 w-4" /> {savingSteamId ? 'Saqlanmoqda...' : 'Saqlash'}
            </button>
          </div>
        </div>
      ) : (
        <div className="space-y-8">
          {weaponGroups.map((weapon) => {
            const skinsForWeapon = catalog.filter((s) => s.weaponClassname === weapon);
            const current = selectionFor(weapon);
            return (
              <div key={weapon} className="space-y-3">
                <h2 className="text-sm font-mono text-txt-muted uppercase tracking-wider">
                  {WEAPON_LABELS[weapon] || weapon}
                </h2>
                <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4">
                  {skinsForWeapon.map((skin) => {
                    const isSelected = current?.skin === skin.id;
                    return (
                      <button
                        key={skin.id}
                        onClick={() => handlePickSkin(weapon, skin)}
                        disabled={pickingWeapon === weapon}
                        className={`relative p-4 bg-bg-card border text-left transition-all rounded-sm cursor-pointer disabled:opacity-50 disabled:cursor-wait ${
                          isSelected
                            ? 'border-neon-accent shadow-[0_0_15px_rgba(0,255,252,0.15)]'
                            : 'border-border-custom hover:border-neon-accent/40'
                        }`}
                      >
                        {isSelected && (
                          <span className="absolute top-2 right-2 h-5 w-5 bg-neon-accent rounded-full flex items-center justify-center">
                            <Check className="h-3 w-3 text-bg-main" />
                          </span>
                        )}
                        {skin.imageUrl ? (
                          <img src={skin.imageUrl} alt={skin.name} className="w-full h-16 object-contain mb-2" />
                        ) : (
                          <div className="w-full h-16 mb-2 bg-bg-main/50 border border-border-custom rounded-sm flex items-center justify-center">
                            <Palette className="h-6 w-6 text-txt-muted" />
                          </div>
                        )}
                        <div className="text-xs font-bold text-txt-main truncate">{skin.name}</div>
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
export default SkinsPage;
