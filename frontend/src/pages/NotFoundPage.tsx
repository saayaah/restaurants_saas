import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return (
    <div className="p-8 text-center">
      <h1 className="text-xl font-semibold">Page not found</h1>
      <Link className="mt-4 inline-block text-blue-700 underline" to="/">Back to home</Link>
    </div>
  );
}
