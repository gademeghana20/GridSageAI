import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div className="py-24 text-center">
      <div className="label mb-2">404</div>
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p className="mt-2 text-sm text-ink2">The page you are looking for does not exist.</p>
      <Link to="/overview" className="btn-primary mt-6">Back to overview</Link>
    </div>
  );
}
