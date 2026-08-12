import { Skeleton } from "@/components/ui/skeleton";

/**
 * Route-level loading state.
 *
 * Mirrors the page header plus a content block so the layout does not jump
 * when the real content arrives.
 */
export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading">
      <div className="mb-6">
        <Skeleton className="h-3 w-20" />
        <Skeleton className="mt-2 h-6 w-56" />
        <Skeleton className="mt-2.5 h-3 w-96 max-w-full" />
      </div>
      <div className="grid grid-cols-1 divide-y divide-border overflow-hidden rounded-panel border border-border bg-surface sm:grid-cols-2 sm:divide-x sm:divide-y-0 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, index) => (
          <div key={index} className="px-5 py-3.5">
            <Skeleton className="h-3 w-24" />
            <Skeleton className="mt-2.5 h-7 w-16" />
          </div>
        ))}
      </div>
      <div className="mt-6 rounded-panel border border-border bg-surface p-5">
        <Skeleton className="h-3 w-32" />
        <div className="mt-4 space-y-2.5">
          {Array.from({ length: 5 }).map((_, index) => (
            <Skeleton key={index} className="h-4 w-full" />
          ))}
        </div>
      </div>
    </div>
  );
}
