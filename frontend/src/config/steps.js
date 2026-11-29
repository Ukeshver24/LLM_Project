import {
  ChartLine,
  Database,
  FileBarChart,
  FileText,
  Lightbulb,
  Network,
  SlidersHorizontal,
} from 'lucide-react'

// The seven workflow modules from the project report (Chapter 7).
// `phase` = the development phase in which the module gets built.
export const STEPS = [
  {
    number: 1,
    path: '/ingestion',
    label: 'Data Ingestion',
    title: 'Data Ingestion & Stellar Extraction',
    description: 'Upload FITS, CSV or catalogue files, validate them and see the upload status.',
    icon: Database,
    phase: 4,
  },
  {
    number: 2,
    path: '/parsing',
    label: 'Parsing & Preprocessing',
    title: 'Parsing & Preprocessing',
    description: 'Read FITS headers and metadata, process CSV/catalogue files and clean the data.',
    icon: FileText,
    phase: 5,
  },
  {
    number: 3,
    path: '/parameters',
    label: 'Parameter Extraction',
    title: 'Stellar Parameter Extraction',
    description:
      'Extract Object ID, RA, Dec, apparent magnitude, spectral type and effective temperature.',
    icon: SlidersHorizontal,
    phase: 6,
  },
  {
    number: 4,
    path: '/knowledge',
    label: 'Knowledge Retrieval',
    title: 'Knowledge Retrieval (RAG)',
    description: 'Search astronomy papers with vector similarity and show ranked citations.',
    icon: Network,
    phase: 7,
  },
  {
    number: 5,
    path: '/reasoning',
    label: 'LLM Reasoning',
    title: 'LLM Reasoning & Q&A',
    description: 'Ask questions answered from your data and retrieved literature, with sources.',
    icon: Lightbulb,
    phase: 8,
  },
  {
    number: 6,
    path: '/visualize',
    label: 'Visualize Data',
    title: 'Data Visualization & Analysis',
    description: 'Explore transit light curves and stellar absorption spectra with filters.',
    icon: ChartLine,
    phase: 9,
  },
  {
    number: 7,
    path: '/report',
    label: 'Generate Report',
    title: 'Automated Astronomical Insight Report',
    description: 'Summary metrics, AI narrative and references, exported as PDF or CSV.',
    icon: FileBarChart,
    phase: 10,
  },
]
