import Script from 'next/script';
export default function Home(){return <><div id="root"></div><div id="notice" role="status" aria-live="polite"></div><Script src="/app.js" strategy="afterInteractive"/></>}
