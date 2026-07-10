/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { SiteBanner } from '../types';

const ROTATE_MS = 6000;

interface HeroCarouselProps {
  banners: SiteBanner[];
}

export const HeroCarousel: React.FC<HeroCarouselProps> = ({ banners }) => {
  const [active, setActive] = useState(0);

  useEffect(() => {
    if (banners.length < 2) return;
    const timer = setInterval(() => {
      setActive((prev) => (prev + 1) % banners.length);
    }, ROTATE_MS);
    return () => clearInterval(timer);
  }, [banners.length]);

  useEffect(() => {
    setActive(0);
  }, [banners.length === 0]);

  if (banners.length === 0) return null;

  const banner = banners[Math.min(active, banners.length - 1)];

  const content = (
    <div className="relative w-full h-48 sm:h-60 md:h-72 rounded-2xl overflow-hidden border border-border-custom">
      {banners.map((b, idx) => (
        <img
          key={b.id}
          src={b.image}
          alt={b.title}
          className={`absolute inset-0 w-full h-full object-cover transition-opacity duration-700 ${
            idx === active ? 'opacity-100' : 'opacity-0'
          }`}
        />
      ))}
      <div className="absolute inset-0 bg-gradient-to-t from-bg-main/95 via-bg-main/30 to-transparent" />
      <div className="absolute inset-0 flex flex-col justify-end p-5 md:p-8">
        <div className="text-lg md:text-2xl font-display font-black uppercase tracking-wider text-txt-main drop-shadow-lg">
          {banner.title}
        </div>
        {banner.subtitle && (
          <div className="text-xs md:text-sm font-mono text-txt-muted uppercase mt-1">{banner.subtitle}</div>
        )}
      </div>

      {banners.length > 1 && (
        <div className="absolute bottom-3 right-4 flex gap-1.5">
          {banners.map((b, idx) => (
            <button
              key={b.id}
              onClick={(e) => {
                e.preventDefault();
                e.stopPropagation();
                setActive(idx);
              }}
              className={`h-1.5 transition-all rounded-full ${
                idx === active ? 'w-6 bg-neon-accent' : 'w-1.5 bg-txt-muted/40 hover:bg-txt-muted/70'
              }`}
              aria-label={`Slide ${idx + 1}`}
            />
          ))}
        </div>
      )}
    </div>
  );

  return banner.linkUrl ? (
    <a href={banner.linkUrl} target="_blank" rel="noopener noreferrer" className="block">
      {content}
    </a>
  ) : (
    content
  );
};

export default HeroCarousel;
