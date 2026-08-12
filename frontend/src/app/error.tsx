"use client";

import { AlertOctagon } from "lucide-react";
import { useEffect } from "react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Local tool, local console — no error reporting service is contacted.
    console.error("NetScope render error:", error);
  }, [error]);

  return (
    <Card className="mx-auto mt-12 max-w-lg">
      <EmptyState
        icon={AlertOctagon}
        title="Something went wrong"
        description={
          error.message ||
          "An unexpected error occurred while rendering this page. The details were logged to the browser console."
        }
        action={
          <Button variant="secondary" onClick={reset}>
            Try again
          </Button>
        }
      />
      {error.digest ? (
        <p className="border-t border-border px-5 py-2.5 text-center text-xs text-subtle">
          Error reference <span className="data">{error.digest}</span>
        </p>
      ) : null}
    </Card>
  );
}
