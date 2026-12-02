import { useEffect, useState } from 'react';

export default function CountdownTimer({ expiresAt, onExpire }) {
  const calcRemaining = () => {
    if (!expiresAt) return 0;
    return Math.max(0, Math.floor((new Date(expiresAt).getTime() - Date.now()) / 1000));
  };

  const [secondsLeft, setSecondsLeft] = useState(calcRemaining);

  useEffect(() => {
    setSecondsLeft(calcRemaining());
    const id = setInterval(() => {
      const next = calcRemaining();
      setSecondsLeft(next);
      if (next <= 0) {
        clearInterval(id);
        if (onExpire) onExpire();
      }
    }, 1000);
    return () => clearInterval(id);
  }, [expiresAt]);

  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, '0');
  const secs = String(secondsLeft % 60).padStart(2, '0');
  const isUrgent = secondsLeft > 0 && secondsLeft <= 120;

  if (secondsLeft <= 0) {
    return <span className="badge bg-danger">Expired</span>;
  }

  return (
    <span className={`badge ${isUrgent ? 'bg-danger' : 'bg-warning text-dark'} font-monospace`}>
      <i className="bi bi-stopwatch me-1"></i>
      {mins}:{secs}
    </span>
  );
}
