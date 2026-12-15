import { api, sha256Hex } from "@/lib/api";
import type { SignResponse } from "@/lib/types";

export async function uploadAsset(file: File, kind: string): Promise<string> {
  const contentType = file.type || "application/octet-stream";
  const signed = await api<SignResponse>("/v1/uploads/sign", {
    method: "POST",
    body: JSON.stringify({
      filename: file.name,
      content_type: contentType,
      kind,
      byte_size: file.size,
    }),
  });
  const put = await fetch(signed.upload_url, {
    method: "PUT",
    headers: signed.headers,
    body: file,
  });
  if (!put.ok) {
    throw new Error("The upload did not succeed. The file was not stored.");
  }
  const asset = await api<{ id: string }>("/v1/assets", {
    method: "POST",
    body: JSON.stringify({
      storage_key: signed.storage_key,
      kind,
      sha256: await sha256Hex(file),
      filename: file.name,
      content_type: contentType,
      byte_size: file.size,
    }),
  });
  return asset.id;
}
