/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  images: {
    formats: ["image/avif", "image/webp"],
  },
  // Same-origin API proxy: browser calls to /api/* are forwarded to the
  // backend. Server Components fetch the API directly via NEXT_PUBLIC_API_URL.
  // In production, set API_PROXY_URL to the real API origin.
  async headers() {
    return [{source:"/:path*",headers:[
      {key:"X-Content-Type-Options",value:"nosniff"},
      ...(process.env.NODE_ENV === "production" ? [{key:"X-Frame-Options",value:"DENY"}] : []),
      {key:"Referrer-Policy",value:"no-referrer"},
      {key:"Permissions-Policy",value:"camera=(), microphone=(), geolocation=()"},
    ]}, ...["/dashboard/:path*", "/admin/:path*", "/learn/:path*", "/api/session/:path*"].map(source => ({source,headers:[{key:"Cache-Control",value:"no-store"},{key:"X-Robots-Tag",value:"noindex, nofollow"}]}))];
  },
  async rewrites() {
    const target = process.env.API_PROXY_URL ?? "http://localhost:8000";
    return [{ source: "/api/v1/:path*", destination: `${target}/api/v1/:path*` }];
  },
};

export default nextConfig;
