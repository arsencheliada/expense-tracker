import { useRef, useState } from "react";
import { api, type ImportResult } from "../api";

type Props = { onImported: () => void };

export const ImportButton = ({ onImported }: Props) => {
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const upload = async (file: File) => {
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      setResult(await api.importCsv(file));
      onImported();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Import failed.");
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  };

  return (
    <div className="import">
      <input
        ref={input}
        type="file"
        accept=".csv,text/csv"
        hidden
        onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
      />
      <button className="primary" disabled={busy} onClick={() => input.current?.click()}>
        {busy ? "Importing..." : "Import bank CSV"}
      </button>
      {result && (
        <span className="import-result">
          Added {result.created}, skipped {result.duplicates} duplicates
          {result.errors.length > 0 && (
            <details>
              <summary>{result.errors.length} rows with errors</summary>
              <ul>
                {result.errors.map((e) => (
                  <li key={e.line}>Line {e.line}: {e.error}</li>
                ))}
              </ul>
            </details>
          )}
        </span>
      )}
      {error && <span className="error">{error}</span>}
    </div>
  );
};
