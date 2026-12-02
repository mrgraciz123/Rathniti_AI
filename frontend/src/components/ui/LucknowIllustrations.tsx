export function BaraImambaraSilhouette({ className = '' }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 420 130"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="imambaraGrad" x1="0" y1="0" x2="420" y2="130" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#B69A6A" stopOpacity="0.18" />
          <stop offset="55%" stopColor="#E58A27" stopOpacity="0.28" />
          <stop offset="100%" stopColor="#172B40" stopOpacity="0.32" />
        </linearGradient>
      </defs>
      {/* Horizon & trees */}
      <path d="M10 118 Q90 105 170 118 T410 118 L410 130 L10 130 Z" fill="url(#imambaraGrad)" />
      {/* Central dome & minarets inspired by Bara Imambara / Rumi Darwaza */}
      <path
        d="M175 118 L175 72 Q175 46 210 34 Q245 46 245 72 L245 118 Z"
        fill="url(#imambaraGrad)"
      />
      <path d="M210 18 L210 34" stroke="#B69A6A" strokeWidth="2.5" strokeLinecap="round" />
      <circle cx="210" cy="17" r="3" fill="#E58A27" opacity="0.7" />
      {/* Flanking arches & chhatris */}
      <path d="M115 118 L115 82 Q132 68 148 82 L148 118 Z" fill="url(#imambaraGrad)" />
      <path d="M272 118 L272 82 Q288 68 305 82 L305 118 Z" fill="url(#imambaraGrad)" />
      <path d="M152 118 L152 46 Q156 38 160 46 L160 118 Z" fill="url(#imambaraGrad)" />
      <path d="M260 118 L260 46 Q264 38 268 46 L268 118 Z" fill="url(#imambaraGrad)" />
      {/* Cusped central arch */}
      <path d="M196 118 L196 92 Q210 78 224 92 L224 118 Z" fill="#FAF6EE" opacity="0.75" />
    </svg>
  );
}

export function LucknowBusStopIllustration() {
  return (
    <svg
      width="170"
      height="108"
      viewBox="0 0 170 108"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      {/* Subtle Lucknow skyline backdrop */}
      <path
        d="M16 90 L16 62 Q28 50 40 62 L40 90 M126 90 L126 60 Q140 46 154 60 L154 90"
        fill="#EAE3D7"
        opacity="0.7"
      />
      {/* Ground line */}
      <line x1="12" y1="90" x2="158" y2="90" stroke="#B69A6A" strokeWidth="2" strokeLinecap="round" />
      {/* Bus Shelter Roof */}
      <path d="M40 36 L130 30 L134 38 L38 42 Z" fill="#172B40" />
      {/* Pillars */}
      <rect x="48" y="40" width="5" height="50" fill="#172B40" />
      <rect x="118" y="36" width="5" height="54" fill="#172B40" />
      {/* Glass shelter back */}
      <rect x="53" y="42" width="65" height="36" rx="3" fill="#FFFCF5" stroke="#E2DACB" strokeWidth="1.5" />
      {/* Bench */}
      <rect x="58" y="74" width="38" height="5" rx="2" fill="#B69A6A" />
      {/* Glowing saffron transit badge */}
      <circle cx="85" cy="58" r="13" fill="#E58A27" opacity="0.18" />
      <rect x="77" y="51" width="16" height="14" rx="3" fill="#E58A27" />
      <rect x="80" y="54" width="10" height="5" rx="1" fill="#FFFCF5" />
      <circle cx="81" cy="62" r="1.5" fill="#FFFCF5" />
      <circle cx="89" cy="62" r="1.5" fill="#FFFCF5" />
      {/* Stop post */}
      <rect x="136" y="42" width="3" height="48" fill="#315B46" />
      <circle cx="137.5" cy="39" r="6" fill="#315B46" />
    </svg>
  );
}

export function RumiDarwazaGoldIcon() {
  return (
    <svg width="38" height="38" viewBox="0 0 44 44" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <defs>
        <linearGradient id="rumiGold" x1="4" y1="4" x2="40" y2="40" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#FBE5B2" />
          <stop offset="55%" stopColor="#E5A23E" />
          <stop offset="100%" stopColor="#B87A24" />
        </linearGradient>
      </defs>
      {/* Minarets & Dome */}
      <path d="M10 38V14M34 38V14" stroke="url(#rumiGold)" strokeWidth="2" strokeLinecap="round" />
      <circle cx="10" cy="11" r="2" fill="#FBE5B2" />
      <circle cx="34" cy="11" r="2" fill="#FBE5B2" />
      <path d="M13 38V20C13 13.5 17.5 9 22 7C26.5 9 31 13.5 31 20V38" stroke="url(#rumiGold)" strokeWidth="2" />
      {/* Cusped Inner Arch */}
      <path d="M17.5 38V25C17.5 21.5 19.8 19 22 17.5C24.2 19 26.5 21.5 26.5 25V38" stroke="#FBE5B2" strokeWidth="1.6" />
      {/* Base */}
      <line x1="6" y1="38" x2="38" y2="38" stroke="url(#rumiGold)" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

export function SidebarGoldenSkyline() {
  return (
    <svg viewBox="0 0 280 96" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" style={{ width: '100%', height: '100%', display: 'block' }}>
      <defs>
        <radialGradient id="skyGlow" cx="50%" cy="75%" r="55%">
          <stop offset="0%" stopColor="#F5B95A" stopOpacity="0.48" />
          <stop offset="60%" stopColor="#E58A27" stopOpacity="0.16" />
          <stop offset="100%" stopColor="#0E1D2D" stopOpacity="0" />
        </radialGradient>
        <linearGradient id="palaceGold" x1="40" y1="20" x2="240" y2="96" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#F8DDA2" />
          <stop offset="50%" stopColor="#E59B38" />
          <stop offset="100%" stopColor="#9C6419" />
        </linearGradient>
      </defs>
      {/* Warm golden glow behind monument */}
      <rect x="0" y="0" width="280" height="96" fill="url(#skyGlow)" />
      {/* Subtle jaali arch ring */}
      <circle cx="220" cy="48" r="46" stroke="#F3C87B" strokeWidth="0.8" strokeDasharray="3 3" opacity="0.28" />
      {/* Illuminated Bara Imambara / Rumi Darwaza silhouette */}
      <path
        d="M18 92 L18 68 Q32 58 46 68 L46 92 M234 92 L234 68 Q248 58 262 68 L262 92"
        fill="url(#palaceGold)"
        opacity="0.55"
      />
      <path
        d="M58 92 L58 60 Q72 48 86 60 L86 92 M194 92 L194 60 Q208 48 222 60 L222 92"
        fill="url(#palaceGold)"
        opacity="0.72"
      />
      {/* Central grand dome & minarets */}
      <path d="M98 92 L98 40 Q101 32 104 40 L104 92 M176 92 L176 40 Q179 32 182 40 L182 92" fill="url(#palaceGold)" opacity="0.9" />
      <path d="M110 92 L110 52 Q110 30 140 20 Q170 30 170 52 L170 92 Z" fill="url(#palaceGold)" />
      <line x1="140" y1="10" x2="140" y2="20" stroke="#FBE5B2" strokeWidth="2" strokeLinecap="round" />
      <circle cx="140" cy="9" r="2.2" fill="#FBE5B2" />
      {/* Lit archway */}
      <path d="M130 92 L130 70 Q140 58 150 70 L150 92 Z" fill="#FFF3D6" opacity="0.85" />
      {/* Sweeping golden foreground wave */}
      <path d="M0 84 Q85 98 185 80 T280 86 L280 96 L0 96 Z" fill="#E59B38" opacity="0.42" />
      <path d="M0 85 Q85 99 185 81 T280 87" stroke="#FBE5B2" strokeWidth="1.4" opacity="0.85" />
    </svg>
  );
}
