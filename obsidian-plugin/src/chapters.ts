import { execFile } from "child_process";
import chapterScript from "../../book_chapters.py";
import { resolveBookSourcePath } from "./cover";
import type { BookSourceInfo } from "./db";
import type { Note } from "./types";

type Group = [number, string, string[]];

/** 与 CLI 共用目录解析器，只传书源路径、目录节点和位置，不传批注或摘录。 */
export async function chapterGroups(
  keys: string[],
  info: Map<string, BookSourceInfo>,
  rows: Note[],
  notes: Note[]
): Promise<Group[]> {
  const sources = Object.fromEntries(keys.map((key) => {
    const book = info.get(key);
    return [key, book ? resolveBookSourcePath(book) : null];
  }));
  const markers = Object.fromEntries(keys.map((key) => [
    key, rows.filter((r) => r.ZBOOKMD5 === key && r.ZTYPE === 6)
      .map((r) => [r.ZSTARTPAGE, r.ZSTARTPOS, r.ZNOTETITLE]),
  ]));
  if (!keys.some((k) => sources[k] || markers[k].length)) return [];
  const input = JSON.stringify({
    sources, markers,
    notes: notes.map((n) => [n.ZBOOKMD5, n.ZSTARTPAGE, n.ZSTARTPOS, n.ZNOTEID]),
  });
  return new Promise((resolve) => {
    const child = execFile("/usr/bin/python3", ["-I", "-c", chapterScript],
      { timeout: 20000 * keys.length, maxBuffer: 8 * 1024 * 1024 },
      (err, stdout) => {
        if (err) return resolve([]);
        try {
          resolve(JSON.parse(stdout));
        } catch {
          resolve([]);
        }
      });
    child.stdin?.on("error", () => resolve([]));
    child.stdin?.end(input);
  });
}
