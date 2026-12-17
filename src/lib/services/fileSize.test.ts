import { describe, expect, it } from "vitest";

import { formatFileSize } from "./fileSize";

// spec-028 V8: the four cases named in the SPEC, plus the 1 MB boundary and
// the numbers the three cards show in the e2e fixture (4 KB binary,
// 136,704-byte demo.exe, 32-byte demo.mp4).
describe("formatFileSize", () => {
  it("shows KB below 1 MB and MB from 1 MB up, one decimal", () => {
    expect(formatFileSize(999)).toBe("1.0 KB");
    expect(formatFileSize(1536)).toBe("1.5 KB");
    expect(formatFileSize(1_572_864)).toBe("1.5 MB");
    expect(formatFileSize(0)).toBe("0.0 KB");
  });

  it("switches unit exactly at 1 MB", () => {
    expect(formatFileSize(1_048_575)).toBe("1024.0 KB");
    expect(formatFileSize(1_048_576)).toBe("1.0 MB");
  });

  it("matches what the cards render in the e2e fixture", () => {
    expect(formatFileSize(4096)).toBe("4.0 KB");
    expect(formatFileSize(136_704)).toBe("133.5 KB");
    expect(formatFileSize(32)).toBe("0.0 KB");
  });

  it("never prints NaN or a negative size", () => {
    expect(formatFileSize(Number.NaN)).toBe("0.0 KB");
    expect(formatFileSize(-5)).toBe("0.0 KB");
    expect(formatFileSize(Number.POSITIVE_INFINITY)).toBe("0.0 KB");
  });
});
