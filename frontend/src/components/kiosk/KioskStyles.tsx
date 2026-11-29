// Keyframes used by the kiosk (index.css is shared and not edited by the kiosk).
export default function KioskStyles() {
  return (
    <style>{`
      @keyframes kiosk-ring { 0% { transform: scale(1); opacity: .9 } 100% { transform: scale(1.5); opacity: 0 } }
      @keyframes kiosk-spin { to { transform: rotate(360deg) } }
      @keyframes kiosk-rise { from { opacity: 0; transform: translateY(14px) } to { opacity: 1; transform: none } }
      @keyframes kiosk-flash { 0%,100% { background-color: #991b1b } 50% { background-color: #b91c1c } }
      @keyframes kiosk-pop { 0% { transform: scale(.9); opacity: 0 } 60% { transform: scale(1.04) } 100% { transform: scale(1); opacity: 1 } }
      @keyframes kiosk-breathe { 0%,100% { transform: scale(1); opacity: .85 } 50% { transform: scale(1.1); opacity: 1 } }
      @keyframes kiosk-dot { 0%,100% { transform: translateY(0); opacity: .5 } 50% { transform: translateY(-10px); opacity: 1 } }
      @keyframes kiosk-fade { from { opacity: 0; transform: translateX(16px) } to { opacity: 1; transform: none } }
      @keyframes kiosk-bar { from { transform: scaleX(0) } to { transform: scaleX(1) } }
      /* Focus ring for keyboard users (never removed) and Tamil needs more line height. */
      [data-kiosk] :focus-visible { outline: 4px solid #b45309; outline-offset: 3px; border-radius: 12px }
      [data-kiosk] [lang="ta"] { line-height: 1.6 }
      [data-kiosk] [lang="hi"] { line-height: 1.55 }
      .kiosk-breathe { animation: kiosk-breathe 2.6s ease-in-out infinite }
      .kiosk-dot { animation: kiosk-dot .9s ease-in-out infinite }
      .kiosk-fade { animation: kiosk-fade .35s ease-out both }
      .kiosk-ring { animation: kiosk-ring 1.4s ease-out infinite }
      .kiosk-spin { animation: kiosk-spin .9s linear infinite }
      .kiosk-rise { animation: kiosk-rise .45s ease-out both }
      .kiosk-flash { animation: kiosk-flash 3.2s ease-in-out infinite }
      .kiosk-pop { animation: kiosk-pop .5s ease-out both }
      @media (prefers-reduced-motion: reduce) {
        .kiosk-ring, .kiosk-breathe, .kiosk-flash, .kiosk-dot { animation: none !important }
        .kiosk-rise, .kiosk-pop, .kiosk-fade { animation: none !important; opacity: 1 !important; transform: none !important }
        .kiosk-spin { animation-duration: 2.5s !important }
      }
    `}</style>
  );
}
