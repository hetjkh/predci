import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import ErrorMessage from '../components/ErrorMessage'
import FactorChart from '../components/FactorChart'
import { useAuth } from '../context/AuthContext'

const initialForm = {
  study_hours: 4,
  attendance: 85,
  previous_score: 72,
  sleep_hours: 7,
  assignments_completed: 8,
}

const downloadFormats = [
  { extension: 'xlsx', label: 'Excel' },
  { extension: 'csv', label: 'CSV' },
  { extension: 'json', label: 'JSON' },
  { extension: 'tsv', label: 'TSV' },
]

export default function Home() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState(initialForm)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [uploading, setUploading] = useState(false)

  const chartData = useMemo(
    () => [
      { name: 'Study hrs', value: Number(form.study_hours) || 0 },
      { name: 'Attendance', value: Number(form.attendance) || 0 },
      { name: 'Prev score', value: Number(form.previous_score) || 0 },
      { name: 'Sleep hrs', value: Number(form.sleep_hours) || 0 },
      { name: 'Assignments', value: Number(form.assignments_completed) || 0 },
    ],
    [form],
  )

  function updateField(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
  }

  function validate() {
    const studyHours = Number(form.study_hours)
    const attendance = Number(form.attendance)
    const previousScore = Number(form.previous_score)
    const sleepHours = Number(form.sleep_hours)
    const assignments = Number(form.assignments_completed)

    if (
      [studyHours, attendance, previousScore, sleepHours, assignments].some(
        (value) => Number.isNaN(value),
      )
    ) {
      return 'All fields must be valid numbers.'
    }
    if (studyHours < 0 || studyHours > 16) {
      return 'Study hours must be between 0 and 16.'
    }
    if (attendance < 0 || attendance > 100) {
      return 'Attendance must be between 0 and 100.'
    }
    if (previousScore < 0 || previousScore > 100) {
      return 'Previous score must be between 0 and 100.'
    }
    if (sleepHours < 0 || sleepHours > 14) {
      return 'Sleep hours must be between 0 and 14.'
    }
    if (assignments < 0 || assignments > 20) {
      return 'Assignments completed must be between 0 and 20.'
    }
    return null
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')

    const validationError = validate()
    if (validationError) {
      setError(validationError)
      return
    }

    const payload = {
      study_hours: Number(form.study_hours),
      attendance: Number(form.attendance),
      previous_score: Number(form.previous_score),
      sleep_hours: Number(form.sleep_hours),
      assignments_completed: Number(form.assignments_completed),
    }

    setSubmitting(true)
    try {
      const result = await api.predict(payload)
      navigate('/result', { state: { latest: result } })
    } catch (err) {
      setError(err.message || 'Prediction failed')
    } finally {
      setSubmitting(false)
    }
  }

  async function handleFileUpload(event) {
    event.preventDefault()
    setError('')
    const file = event.currentTarget.elements.dataset.files[0]
    if (!file) {
      setError('Choose an Excel, CSV, JSON, or TSV dataset first.')
      return
    }

    const extension = file.name.toLowerCase().split('.').pop()
    if (!['xlsx', 'csv', 'json', 'tsv'].includes(extension)) {
      setError('Only .xlsx, .csv, .json, and .tsv datasets are supported.')
      return
    }

    setUploading(true)
    try {
      const batch = await api.predictFile(file)
      navigate('/result', {
        state: {
          batch,
          latest: batch.cleaned_rows[0] || null,
        },
      })
    } catch (err) {
      setError(err.message || 'Dataset cleaning and prediction failed')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="panel-header">
          <p className="eyebrow">Questionnaire</p>
          <h1>Hello, {user?.name || 'student'}</h1>
          <p>
            Enter study habits below. The model will predict an exam score and
            generate a remark for the dashboard.
          </p>
        </div>

        <ErrorMessage message={error} />

        <form className="form-grid two-col" onSubmit={handleSubmit}>
          <label>
            Study hours / day
            <input
              type="number"
              name="study_hours"
              min="0"
              max="16"
              step="0.5"
              value={form.study_hours}
              onChange={updateField}
              required
            />
          </label>

          <label>
            Attendance (%)
            <input
              type="number"
              name="attendance"
              min="0"
              max="100"
              step="1"
              value={form.attendance}
              onChange={updateField}
              required
            />
          </label>

          <label>
            Previous score
            <input
              type="number"
              name="previous_score"
              min="0"
              max="100"
              step="1"
              value={form.previous_score}
              onChange={updateField}
              required
            />
          </label>

          <label>
            Sleep hours / day
            <input
              type="number"
              name="sleep_hours"
              min="0"
              max="14"
              step="0.5"
              value={form.sleep_hours}
              onChange={updateField}
              required
            />
          </label>

          <label>
            Assignments completed
            <input
              type="number"
              name="assignments_completed"
              min="0"
              max="20"
              step="1"
              value={form.assignments_completed}
              onChange={updateField}
              required
            />
          </label>

          <div className="form-actions">
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => setForm(initialForm)}
            >
              Reset
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Predicting...' : 'Predict result'}
            </button>
          </div>
        </form>
      </section>

      <FactorChart data={chartData} title="Dummy factor chart (preview)" />

      <section className="panel upload-panel">
        <div className="panel-header">
          <p className="eyebrow">Batch cleaning and prediction</p>
          <h2>Upload dirty student data</h2>
          <p>
            Upload any sample format below. Missing values, invalid text, and
            out-of-range numbers will be cleaned before all 50 rows are predicted.
          </p>
        </div>

        <div className="upload-help">
          Required columns: Study Hours, Attendance %, Previous Score, Sleep
          Hours, and Assignments.
        </div>

        <form className="upload-form" onSubmit={handleFileUpload}>
          <label className="file-picker">
            Dataset (.xlsx, .csv, .json, or .tsv)
            <input
              name="dataset"
              type="file"
              accept=".xlsx,.csv,.json,.tsv"
              required
            />
          </label>
          <div className="form-actions">
            {downloadFormats.map((format) => (
              <a
                className="btn btn-ghost"
                href={`/dirty_students.${format.extension}`}
                download
                key={format.extension}
              >
                Download {format.label}
              </a>
            ))}
            <button className="btn btn-primary" type="submit" disabled={uploading}>
              {uploading ? 'Cleaning and predicting...' : 'Upload and predict'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}
