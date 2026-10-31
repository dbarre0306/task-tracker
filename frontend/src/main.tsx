import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { ThemeProvider } from 'next-themes'
import { Provider } from 'react-redux'
import { RouterProvider } from 'react-router'
import { createRouter } from '@/app/router'
import { store } from '@/app/store'
import './index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Provider store={store}>
      <ThemeProvider attribute="class" defaultTheme="system" enableSystem>
        <RouterProvider router={createRouter()} />
      </ThemeProvider>
    </Provider>
  </StrictMode>,
)
