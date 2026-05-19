import { useEffect, useRef } from 'react'
import { createChart, CrosshairMode } from 'lightweight-charts'

export default function LiveChart({ symbol }) {
  const containerRef = useRef(null)
  const chartRef = useRef(null)
  const seriesRef = useRef(null)
  const volSeriesRef = useRef(null)

  useEffect(() => {
    if (!containerRef.current) return

    const chart = createChart(containerRef.current, {
      width: containerRef.current.clientWidth,
      height: 320,
      layout: {
        background: { color: 'transparent' },
        textColor: '#8892a4',
        fontFamily: "'JetBrains Mono', monospace",
        fontSize: 11,
      },
      grid: {
        vertLines: { color: 'rgba(255,255,255,0.04)' },
        horzLines: { color: 'rgba(255,255,255,0.04)' },
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: {
        borderColor: 'rgba(255,255,255,0.07)',
        textColor: '#8892a4',
      },
      timeScale: {
        borderColor: 'rgba(255,255,255,0.07)',
        timeVisible: true,
        secondsVisible: false,
      },
    })

    const candleSeries = chart.addCandlestickSeries({
      upColor:   '#00ff88',
      downColor: '#ff4466',
      borderUpColor:   '#00ff88',
      borderDownColor: '#ff4466',
      wickUpColor:   '#00cc6a',
      wickDownColor: '#cc2244',
    })

    const volSeries = chart.addHistogramSeries({
      color: 'rgba(0,255,136,0.15)',
      priceFormat: { type: 'volume' },
      priceScaleId: 'volume',
      scaleMargins: { top: 0.8, bottom: 0 },
    })

    chartRef.current = chart
    seriesRef.current = candleSeries
    volSeriesRef.current = volSeries

    // Fetch data
    if (symbol) {
      fetch(`/api/chart/${symbol}?days=3`)
        .then(r => r.json())
        .then(data => {
          if (data.bars?.length) {
            candleSeries.setData(data.bars)
            volSeries.setData(data.bars.map(b => ({
              time: b.time,
              value: b.volume,
              color: b.close >= b.open ? 'rgba(0,255,136,0.2)' : 'rgba(255,68,102,0.2)',
            })))
            chart.timeScale().fitContent()
          }
        })
        .catch(() => {})
    }

    const resizeObserver = new ResizeObserver(() => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth })
      }
    })
    resizeObserver.observe(containerRef.current)

    return () => {
      resizeObserver.disconnect()
      chart.remove()
    }
  }, [symbol])

  return (
    <div style={{ position: 'relative' }}>
      <div
        ref={containerRef}
        id={`chart-${symbol}`}
        style={{ width: '100%', height: '320px' }}
      />
    </div>
  )
}
