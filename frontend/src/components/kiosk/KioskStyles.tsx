// Keyframes used by the kiosk (index.css is shared and not edited by the kiosk).
export default function KioskStyles() {
  return (
    <style>{`
      @keyframes kiosk-ring { 0% { transform: scale(1); opacity: .9 } 100% { transform: scale(1.5); opacity: 0 } }
      @keyframes kiosk-spin { to { transform: rotate(360deg) } }
      @keyframes kiosk-rise { from { opacity: 0; transform: translateY(14px) } to { opacity: 1; transform: none } }
      @keyframes kiosk-flash { 0%,100% { background-color: #b91c1c } 50% { background-color: #7f1d1d } }
      @keyframes kiosk-pop { 0% { transform: scale(.9); opacity: 0 } 60% { transform: scale(1.04) } 100% { transform: scale(1); opacity: 1 } }
      .kiosk-ring { animation: kiosk-ring 1.4s ease-out infinite }
      .kiosk-spin { animation: kiosk-spin .9s linear infinite }
      .kiosk-rise { animation: kiosk-rise .45s ease-out both }
      .kiosk-flash { animation: kiosk-flash 1.1s ease-in-out infinite }
      .kiosk-pop { animation: kiosk-pop .5s ease-out both }
    `}</style>
  );
}
