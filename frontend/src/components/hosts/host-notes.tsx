"use client";

import { Pencil, Plus, Trash2, X } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { ConfirmDialog } from "@/components/confirm-dialog";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";
import { createNote, deleteNote, updateNote } from "@/lib/client";
import { formatRelative } from "@/lib/format";
import type { Note } from "@/types/api";

/**
 * Working notes pinned to an address.
 *
 * Notes are attached to the IP rather than to a scan, so an observation like
 * "revisit the HTTP service" survives every rescan of the same box.
 */
export function HostNotes({
  ipAddress,
  initialNotes,
}: {
  ipAddress: string;
  initialNotes: Note[];
}) {
  const [notes, setNotes] = useState(initialNotes);
  const [draft, setDraft] = useState("");
  const [composing, setComposing] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleCreate() {
    const body = draft.trim();
    if (!body) return;
    setBusy(true);
    try {
      const note = await createNote(ipAddress, body);
      setNotes((current) => [note, ...current]);
      setDraft("");
      setComposing(false);
      toast.success("Note saved");
    } catch (error) {
      toast.error("Could not save note", {
        description: error instanceof Error ? error.message : undefined,
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleUpdate(noteId: string) {
    const body = editDraft.trim();
    if (!body) return;
    setBusy(true);
    try {
      const updated = await updateNote(ipAddress, noteId, body);
      setNotes((current) =>
        current.map((note) => (note.id === noteId ? updated : note)),
      );
      setEditingId(null);
      toast.success("Note updated");
    } catch (error) {
      toast.error("Could not update note", {
        description: error instanceof Error ? error.message : undefined,
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(noteId: string) {
    try {
      await deleteNote(ipAddress, noteId);
      setNotes((current) => current.filter((note) => note.id !== noteId));
      toast.success("Note deleted");
    } catch (error) {
      toast.error("Could not delete note", {
        description: error instanceof Error ? error.message : undefined,
      });
    }
  }

  return (
    <div>
      {composing ? (
        <div className="space-y-2 border-b border-border p-4">
          <Textarea
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="Investigate HTTP service during HTB lab…"
            aria-label="New note"
            autoFocus
          />
          <div className="flex justify-end gap-2">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setComposing(false);
                setDraft("");
              }}
            >
              Cancel
            </Button>
            <Button size="sm" onClick={handleCreate} disabled={!draft.trim() || busy}>
              Save note
            </Button>
          </div>
        </div>
      ) : (
        <div className="border-b border-border p-3">
          <Button variant="ghost" size="sm" onClick={() => setComposing(true)}>
            <Plus className="size-4" aria-hidden />
            Add note
          </Button>
        </div>
      )}

      {notes.length === 0 ? (
        <p className="px-5 py-6 text-sm text-subtle">
          No notes yet. Notes stay attached to this address across every scan.
        </p>
      ) : (
        <ul className="divide-y divide-border">
          {notes.map((note) => (
            <li key={note.id} className="group px-5 py-3.5">
              {editingId === note.id ? (
                <div className="space-y-2">
                  <Textarea
                    value={editDraft}
                    onChange={(event) => setEditDraft(event.target.value)}
                    aria-label="Edit note"
                    autoFocus
                  />
                  <div className="flex justify-end gap-2">
                    <Button variant="ghost" size="sm" onClick={() => setEditingId(null)}>
                      <X className="size-4" aria-hidden />
                      Cancel
                    </Button>
                    <Button
                      size="sm"
                      onClick={() => handleUpdate(note.id)}
                      disabled={!editDraft.trim() || busy}
                    >
                      Save
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <p className="whitespace-pre-wrap text-sm leading-relaxed text-foreground">
                      {note.body}
                    </p>
                    <p className="mt-1 text-xs text-subtle">
                      {formatRelative(note.updated_at)}
                      {note.updated_at !== note.created_at ? " (edited)" : ""}
                    </p>
                  </div>
                  <div className="flex shrink-0 gap-0.5 opacity-0 transition-opacity focus-within:opacity-100 group-hover:opacity-100">
                    <Button
                      variant="ghost"
                      size="icon"
                      className="size-7"
                      aria-label="Edit note"
                      onClick={() => {
                        setEditingId(note.id);
                        setEditDraft(note.body);
                      }}
                    >
                      <Pencil className="size-3.5" aria-hidden />
                    </Button>
                    <ConfirmDialog
                      trigger={
                        <Button
                          variant="ghost"
                          size="icon"
                          className="size-7 hover:text-danger"
                          aria-label="Delete note"
                        >
                          <Trash2 className="size-3.5" aria-hidden />
                        </Button>
                      }
                      title="Delete this note?"
                      description="This note will be permanently removed."
                      confirmLabel="Delete"
                      onConfirm={() => handleDelete(note.id)}
                    />
                  </div>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
