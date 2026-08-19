export default function Disclaimer({ compact = false }) {
  return (
    <div
      className={`status-ribbon status-ribbon--caution bg-caution-50 rounded-lg font-body text-caution-700 ${
        compact ? "px-3 py-2 text-xs" : "px-4 py-3 text-sm"
      }`}
    >
      Sokkary أداة مساعدة معتمدة على إرشادات WHO وNICE الرسمية، وليست بديلاً عن
      استشارة الطبيب المعالج. القرار العلاجي النهائي دائماً للطبيب.
    </div>
  );
}
