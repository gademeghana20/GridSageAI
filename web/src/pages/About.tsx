import { CheckCircle2, Database, Download, Eraser, LineChart, Search, TriangleAlert } from "lucide-react";
import { PageHeader } from "../components/ui";

const STEPS = [
  { icon: Download, title: "Collect", text: "Hourly grid data for Germany, 2015 – Sep 2020, from the ENTSO-E Transparency Platform." },
  { icon: Eraser, title: "Clean", text: "Impossible values removed and short gaps filled — every change is flagged." },
  { icon: Database, title: "Organise", text: "Stored in a database and checked against the original source." },
  { icon: Search, title: "Analyse", text: "Daily, weekly and seasonal patterns, prices and the role of wind and solar." },
  { icon: LineChart, title: "Forecast", text: "Next-day demand predicted hour by hour and compared with the official forecast." },
  { icon: TriangleAlert, title: "Detect", text: "Unusual hours flagged and matched to holidays and other calendar events." },
];

const CHECKS = [
  "The downloaded data matches the published original exactly.",
  "Every number on this site was cross-checked against an independent calculation.",
  "Forecasts were tested on a year the model had never seen, using only data available at the time.",
  "The anomaly detector was tested with artificial spikes and dips of known size.",
];

export default function About() {
  return (
    <>
      <PageHeader eyebrow="About" title="About this project">
        GridSage turns six years of public grid data into clear insights about how Germany uses electricity.
      </PageHeader>

      <section className="card p-5 sm:p-6">
        <h2 className="mb-4 text-[16px] font-semibold tracking-tight">How the numbers are made</h2>
        <ol className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {STEPS.map(({ icon: Icon, title, text }, i) => (
            <li key={title} className="flex gap-3 rounded border border-line bg-sunken p-4">
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-brandsoft text-brand"><Icon size={17} /></span>
              <span>
                <span className="block text-[14px] font-medium"><span className="tnum mr-1.5 text-muted">{i + 1}.</span>{title}</span>
                <span className="mt-0.5 block text-[13px] leading-relaxed text-ink2">{text}</span>
              </span>
            </li>
          ))}
        </ol>
      </section>

      <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section className="card p-5 sm:p-6">
          <h2 className="mb-4 text-[16px] font-semibold tracking-tight">How the results were checked</h2>
          <ul className="space-y-3">
            {CHECKS.map((c) => (
              <li key={c} className="flex gap-2.5 text-[14px] leading-relaxed text-ink2">
                <CheckCircle2 size={18} className="mt-0.5 shrink-0 text-brand" />{c}
              </li>
            ))}
          </ul>
        </section>

        <section className="card p-5 sm:p-6">
          <h2 className="mb-4 text-[16px] font-semibold tracking-tight">Good to know</h2>
          <ul className="list-disc space-y-2 pl-5 text-[14px] leading-relaxed text-ink2">
            <li>Historical data for Germany as a whole (2015 – Sep 2020), not live.</li>
            <li>"Wind + solar" does not include other renewables such as hydro or biomass.</li>
            <li>Electricity prices are available from September 2018 onwards.</li>
            <li>Weather is not included, which limits forecast accuracy.</li>
            <li>Patterns shown are associations — they do not prove causes.</li>
          </ul>
        </section>
      </div>

      <section className="card mt-4 p-5 sm:p-6">
        <h2 className="mb-3 text-[16px] font-semibold tracking-tight">Data source and credits</h2>
        <p className="text-[14px] leading-relaxed text-ink2">
          Original source: <b className="font-medium text-ink">ENTSO-E Transparency Platform</b>. Data package: Open Power System Data. 2020.
          Data Package Time series. Version 2020-10-06.{" "}
          <a className="link" href="https://doi.org/10.25832/time_series/2020-10-06" target="_blank" rel="noreferrer">https://doi.org/10.25832/time_series/2020-10-06</a>.
          This is an independent, non-commercial project, not affiliated with or endorsed by ENTSO-E, its members or OPSD.
        </p>
      </section>
    </>
  );
}
