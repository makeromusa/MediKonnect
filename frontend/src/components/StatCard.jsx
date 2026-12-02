export default function StatCard({ title, value, subtitle, icon, color = 'success' }) {
  return (
    <div className="col-md-3 col-sm-6">
      <div className="card border-0 shadow-sm h-100">
        <div className="card-body d-flex align-items-center justify-content-between">
          <div>
            <div className="text-muted small fw-semibold text-uppercase">{title}</div>
            <div className="fs-4 fw-bold mt-1">{value}</div>
            {subtitle && <div className="small text-muted mt-1">{subtitle}</div>}
          </div>
          <div className={`bg-${color}-subtle text-${color} rounded-circle d-flex align-items-center justify-content-center`} style={{ width: 48, height: 48 }}>
            <i className={`bi ${icon} fs-4`}></i>
          </div>
        </div>
      </div>
    </div>
  );
}
