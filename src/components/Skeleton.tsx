/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';

interface SkeletonProps {
  className?: string;
  type?: 'card' | 'row' | 'profile' | 'square' | 'line';
  count?: number;
}

export const Skeleton: React.FC<SkeletonProps> = ({ className = '', type = 'line', count = 1 }) => {
  const renderSkeleton = () => {
    switch (type) {
      case 'card':
        return (
          <div className={`p-5 bg-bg-card border border-border-custom angled-top-right animate-pulse flex flex-col gap-4 ${className}`}>
            <div className="h-6 w-1/3 bg-txt-muted/20 rounded-sm"></div>
            <div className="h-10 w-2/3 bg-txt-muted/15 rounded-sm"></div>
            <div className="h-4 w-full bg-txt-muted/10 rounded-sm"></div>
          </div>
        );
      case 'row':
        return (
          <div className={`p-4 bg-bg-card/50 border-b border-border-custom animate-pulse flex items-center justify-between gap-4 ${className}`}>
            <div className="flex items-center gap-3 flex-1">
              <div className="h-8 w-8 rounded-sm bg-txt-muted/20"></div>
              <div className="h-5 w-1/3 bg-txt-muted/15 rounded-sm"></div>
            </div>
            <div className="h-5 w-20 bg-txt-muted/10 rounded-sm"></div>
            <div className="h-5 w-16 bg-txt-muted/10 rounded-sm"></div>
          </div>
        );
      case 'profile':
        return (
          <div className={`p-6 bg-bg-card border border-border-custom angled-both animate-pulse flex flex-col md:flex-row items-center gap-6 ${className}`}>
            <div className="h-24 w-24 rounded-sm bg-txt-muted/20 flex-shrink-0"></div>
            <div className="flex-1 flex flex-col gap-3 w-full">
              <div className="h-8 w-1/4 bg-txt-muted/15 rounded-sm"></div>
              <div className="h-4 w-1/3 bg-txt-muted/10 rounded-sm"></div>
              <div className="h-6 w-full bg-txt-muted/5 rounded-sm mt-2"></div>
            </div>
          </div>
        );
      case 'square':
        return <div className={`animate-pulse bg-txt-muted/20 rounded-sm ${className}`} />;
      case 'line':
      default:
        return <div className={`animate-pulse h-4 bg-txt-muted/15 rounded-sm ${className}`} />;
    }
  };

  return (
    <>
      {Array.from({ length: count }).map((_, idx) => (
        <React.Fragment key={idx}>
          {renderSkeleton()}
        </React.Fragment>
      ))}
    </>
  );
};
export default Skeleton;
