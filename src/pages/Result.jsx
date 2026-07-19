import { useEffect, useMemo, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api } from '../api/client'
import ErrorMessage from '../components/ErrorMessage'
import FactorChart from '../components/FactorChart'
import Loading from '../components/Loading'
import MetricCard from '../components/MetricCard'

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleString()
}

export default function Result() {
  const location = useLocation()
  const [latest, setLatest] = useState(location.state?.latest || null)
  const [batch] = useState(location.state?.batch || null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true

    async function loadHistory() {
      setLoading(true)
      setError('')
      try {
        const rows = await api.predictions()
        if (!active) return
        setHistory(rows)
        setLatest((current) => current || rows[0] || null)
      } catch (err) {
        if (active) {
          setError(err.message || 'Failed to load prediction history')
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    loadHistory()
    return () => {
      active = false
    }
  }, [])

  const chartData = useMemo(() => {
    if (!latest) return []
    return [
      { name: 'Study hrs', value: latest.study_hours },
      { name: 'Attendance', value: latest.attendance },
      { name: 'Prev score', value: latest.previous_score },
      { name: 'Sleep hrs', value: latest.sleep_hours },
      { name: 'Assignments', value: latest.assignments_completed },
    ]
  }, [latest])

  function downloadCleanedData() {
    if (!batch?.cleaned_rows?.length) return
    const columns = [
      'study_hours',
      'attendance',
      'previous_score',
      'sleep_hours',
      'assignments_completed',
      'predicted_score',
      'category',
      'remark',
    ]
    const escapeCell = (value) => `"${String(value ?? '').replaceAll('"', '""')}"`
    const csv = [
      columns.join(','),
      ...batch.cleaned_rows.map((row) =>
        columns.map((column) => escapeCell(row[column])).join(','),
      ),
    ].join('\n')
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }))
    const link = document.createElement('a')
    link.href = url
    link.download = `cleaned_${batch.source_file.replace(/\.[^.]+$/, '')}.csv`
    link.click()
    URL.revokeObjectURL(url)
  }

  if (loading && !latest) {
    return <Loading label="Loading dashboard..." />
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-header">
          <p className="eyebrow">Result dashboard</p>
          <h1>Prediction overview</h1>
          <p>
            Review the predicted score, performance category, remark, and your
            previous prediction records.
          </p>
        </div>

        <ErrorMessage message={error} />

        {!latest ? (
          <div className="empty-state">
            <h2>No predictions yet</h2>
            <p>Submit the questionnaire on the home page to generate a result.</p>
            <Link className="btn btn-primary" to="/">
              Go to questionnaire
            </Link>
          </div>
        ) : (
          <>
            <div className="metrics-grid">
              <MetricCard
                label="Predicted score"
                value={latest.predicted_score}
                hint="Out of 100"
              />
              <MetricCard
                label="Category"
                value={latest.category}
                hint="Performance band"
              />
              <MetricCard
                label="Created"
                value={formatDate(latest.created_at)}
                hint="Latest prediction time"
              />
            </div>

            <div className="remark-box">
              <h2>Remark</h2>
              <p>{latest.remark}</p>
            </div>
          </>
        )}
      </section>

      {latest ? <FactorChart data={chartData} title="Submitted factors" /> : null}

      {batch ? (
        <section className="panel">
          <div className="panel-header panel-header-actions">
            <div>
              <p className="eyebrow">Cleaned upload result</p>
              <h2>{batch.source_file}</h2>
              <p>
                {batch.total_rows} rows cleaned and predicted.{' '}
                {batch.cleaning_summary}
              </p>
            </div>
            <button className="btn btn-primary" type="button" onClick={downloadCleanedData}>
              Download cleaned CSV
            </button>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Row</th>
                  <th>Study</th>
                  <th>Attendance</th>
                  <th>Previous</th>
                  <th>Sleep</th>
                  <th>Assignments</th>
                  <th>Prediction</th>
                  <th>Category</th>
                </tr>
              </thead>
              <tbody>
                {batch.cleaned_rows.map((row, index) => (
                  <tr key={row.id}>
                    <td>{index + 1}</td>
                    <td>{row.study_hours}</td>
                    <td>{row.attendance}%</td>
                    <td>{row.previous_score}</td>
                    <td>{row.sleep_hours}</td>
                    <td>{row.assignments_completed}</td>
                    <td>{row.predicted_score}</td>
                    <td>
                      <span className={`badge badge-${row.category.toLowerCase()}`}>
                        {row.category.replaceAll('_', ' ')}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      ) : null}

      <section className="panel">
        <div className="panel-header">
          <h2>Prediction history</h2>
          <p>Saved records for your account.</p>
        </div>

        {history.length === 0 ? (
          <div className="empty-state compact">
            <p>History is empty. Run a prediction to start tracking results.</p>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Score</th>
                  <th>Category</th>
                  <th>Study</th>
                  <th>Attendance</th>
                  <th>Remark</th>
                </tr>
              </thead>
              <tbody>
                {history.map((row) => (
                  <tr key={row.id}>
                    <td>{formatDate(row.created_at)}</td>
                    <td>{row.predicted_score}</td>
                    <td>
                      <span className={`badge badge-${row.category.toLowerCase()}`}>
                        {row.category}
                      </span>
                    </td>
                    <td>{row.study_hours}</td>
                    <td>{row.attendance}%</td>
                    <td className="remark-cell">{row.remark}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
