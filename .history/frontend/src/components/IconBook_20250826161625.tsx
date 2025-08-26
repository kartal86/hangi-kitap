export default function IconBook({ size=18 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden>
      <path fill="currentColor"
        d="M5 3h11a3 3 0 0 1 3 3v12.5a.5.5 0 0 1-.8.4c-1.2-.9-2.7-1.4-4.2-1.4H6a2 2 0 0 0-2 2V6a3 3 0 0 1 3-3Zm0 15h8a6 6 0 0 1 3 .8V6a1 1 0 0 0-1-1H7a2 2 0 0 0-2 2v11Z"/>
    </svg>
  );
}
