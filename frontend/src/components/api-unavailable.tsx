import { PlugZap } from "lucide-react";

import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

/**
 * Shown when a page cannot reach the backend at all.
 *
 * Rendering an empty dashboard here would be a lie — "0 hosts" and "cannot
 * connect" are different facts, and the user needs to know which one they have.
 */
export function ApiUnavailable() {
  return (
    <Card>
      <EmptyState
        icon={PlugZap}
        title="Cannot reach the NetScope API"
        description={
          "The interface is running, but the backend is not responding. " +
          "With Docker Compose, check that the backend container started; " +
          "running locally, make sure uvicorn is up on port 8000."
        }
      />
      <div className="border-t border-border px-5 py-3">
        <p className="eyebrow mb-1.5">Check the backend</p>
        <code className="data block text-foreground/80">docker compose ps</code>
        <code className="data mt-1 block text-foreground/80">
          docker compose logs backend
        </code>
      </div>
    </Card>
  );
}
