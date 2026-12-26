const STEPS = [
  ["1. Problem", "Can past data tell us whether a PSX stock will rise, or move sharply, over 1 or 5 trading days?"],
  ["2. Data", "Daily PSX prices, the KSE-100 index, Brent oil, USD/PKR and the State Bank policy rate."],
  ["3. Preparation", "Handle missing values, adjust for corporate actions, check outliers and build features. Macro values come from earlier dates only."],
  ["4. Modelling", "Classification, clustering, nearest neighbours, association rules, sequence mining, forecasting and anomaly detection."],
  ["5. Evaluation", "Older data trains, later data validates and the newest data tests. Models are compared with simple guesses using ROC-AUC, accuracy and confusion matrices."],
  ["6. Deployment", "Python writes the results to files and this website displays them. A scheduled job refreshes them."],
];

export default function Methodology() {
  return (
    <main style={{ maxWidth: 760, margin: "0 auto", padding: 24 }}>
      <h1>Methodology (CRISP-DM)</h1>
      {STEPS.map(([t, d]) => (
        <section key={t}><h2>{t}</h2><p>{d}</p></section>
      ))}
      <p><strong>Limits:</strong> the test period has been looked at more than once while the project was improved, so treat small gains with caution. This is not financial advice.</p>
      <p><a href="/">Back to the dashboard</a></p>
    </main>
  );
}
