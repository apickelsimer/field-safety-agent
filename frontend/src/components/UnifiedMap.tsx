import * as React from 'react';
import { UnifiedMapProps, Emergency } from '@/types/emergency';

const UnifiedMap: React.FC<UnifiedMapProps> = ({ centerPoint, description, emergencies }: UnifiedMapProps) => {
  const lat = centerPoint[1];
  const lng = centerPoint[0];
  const mapUrl = `https://maps.google.com/maps?q=${lat},${lng}&z=14&output=embed`;

  const addressString = description && description.includes("Substation") 
    ? `${description}, Victoria, Australia (${lat.toFixed(4)}° S, ${lng.toFixed(4)}° E)`
    : `${description || "Field Infrastructure Site"}, Victoria, Australia (Lat: ${lat.toFixed(4)}, Lng: ${lng.toFixed(4)})`;

  return (
    <div className="flex flex-col space-y-5">
      {/* Elevated Location Overview & Physical Address Card */}
      <div className="m3-card p-5 bg-[var(--m3-surface)] border border-[var(--m3-border)]">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 mb-4 pb-3 border-b border-[var(--m3-border)]">
          <div>
            <h3 className="font-bold text-base text-[var(--m3-text)] flex items-center gap-2">
              <span>Physical Site Address & Mapping</span>
            </h3>
            <p className="text-sm font-medium text-[var(--m3-primary)] mt-0.5 font-mono">
              {addressString}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
              GPS Grounded
            </span>
            <a 
              href={`https://www.google.com/maps/search/?api=1&query=${lat},${lng}`} 
              target="_blank" 
              rel="noreferrer"
              className="px-3 py-1 rounded-lg bg-gradient-to-r from-[#4285f4] to-[#a142f4] hover:opacity-90 text-white text-xs font-semibold transition-all shadow-xs flex items-center gap-1"
            >
              <span>Open in Google Maps</span>
            </a>
          </div>
        </div>

        {/* Google Maps Embed Container */}
        <div className="relative w-full h-[480px] rounded-xl overflow-hidden border border-slate-300 dark:border-slate-700 shadow-inner bg-slate-100 dark:bg-slate-800">
          <iframe
            title="Google Maps Work Order Location"
            width="100%"
            height="100%"
            frameBorder="0"
            scrolling="no"
            marginHeight={0}
            marginWidth={0}
            src={mapUrl}
            className="w-full h-full"
            allowFullScreen
          />
        </div>
      </div>

      {/* VicEmergency Hazard Feeds */}
      {emergencies && emergencies.length > 0 && (
        <div className="m3-card p-4 bg-red-50/90 dark:bg-red-950/40 border-2 border-red-200 dark:border-red-900/60 rounded-xl">
          <div className="flex items-center justify-between mb-3 pb-2 border-b border-red-200 dark:border-red-900/60">
            <h4 className="text-sm font-bold text-red-800 dark:text-red-300 flex items-center gap-2">
              <span>Active VicEmergency Feeds in Vicinity ({emergencies.length})</span>
            </h4>
            <span className="text-xs px-2 py-0.5 rounded bg-red-200 dark:bg-red-900 text-red-800 dark:text-red-200 font-bold">
              20KM PROXIMITY ALERT
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-h-56 overflow-y-auto pr-1">
            {emergencies.map((em: Emergency, idx: number) => (
              <div key={idx} className="bg-[var(--m3-surface)] p-3 rounded-lg border border-red-200 dark:border-red-900/60 shadow-xs text-xs">
                <div className="font-bold text-red-700 dark:text-red-400 flex justify-between gap-2">
                  <span className="truncate">{em.properties.category1 || em.properties.sourceTitle || 'Emergency Incident'}</span>
                  <span className="text-[var(--m3-text-muted)] font-normal flex-shrink-0">{em.properties.status}</span>
                </div>
                <div className="text-[var(--m3-text)] mt-1 font-medium truncate">
                  {em.properties.location || em.properties.category2 || 'Area Incident'}
                </div>
                <div className="text-[var(--m3-text-muted)] text-[10px] mt-2 pt-1 border-t border-[var(--m3-border)] flex justify-between">
                  <span>Source: {em.properties.sourceOrg || 'VicEmergency'}</span>
                  <span>{em.properties.updated ? new Date(em.properties.updated).toLocaleTimeString() : ''}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default UnifiedMap;
