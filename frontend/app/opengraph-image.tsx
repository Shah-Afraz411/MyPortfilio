import { ImageResponse } from "next/og";

export const alt = "Syed Afraz, AI Engineer";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          padding: 96,
          background: "#0a0a0a",
          color: "#fafafa",
        }}
      >
        <div style={{ display: "flex", fontSize: 96 }}>Syed Afraz</div>
        <div style={{ display: "flex", fontSize: 44, marginTop: 16, color: "#a3a3a3" }}>
          AI Engineer
        </div>
        <div style={{ display: "flex", fontSize: 36, marginTop: 48, color: "#d4d4d4" }}>
          Document chatbots, custom image models and FastAPI backends
        </div>
      </div>
    ),
    size
  );
}
