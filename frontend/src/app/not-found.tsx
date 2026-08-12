import { FileQuestion } from "lucide-react";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";

export const metadata = { title: "Not found" };

export default function NotFound() {
  return (
    <Card className="mx-auto mt-12 max-w-lg">
      <EmptyState
        icon={FileQuestion}
        title="Not found"
        description="That page, scan or host does not exist. It may have been deleted, or the address may be mistyped."
        action={
          <Button asChild variant="secondary">
            <Link href="/">Back to overview</Link>
          </Button>
        }
      />
    </Card>
  );
}
