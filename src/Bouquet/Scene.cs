using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Windows.Forms;

namespace Bouquet
{
    /// <summary>
    /// Fullscreen: pink roses shower down while a wrapped bouquet of roses and lilies rises,
    /// blooms, and sways. Click for a burst of petals; Esc (or any key) closes it.
    /// </summary>
    sealed class Scene : Form
    {
        // Timeline, in seconds.
        const float RiseStart = 0.5f, RiseTime = 1.4f;
        const float BloomTime = 0.7f, PopTime = 0.6f;

        static readonly string[] Showers = { "rose_hot", "rose_blush", "rose_pastel", "petal_hot", "petal_blush", "petal_pastel" };

        sealed class Item
        {
            public string Kind, Art;
            public float X, Y, Size, Turn, Delay;
        }

        sealed class Petal
        {
            public Bitmap Img;
            public float X, Y, Vx, Vy, Fall, Sway, SwayRate, Phase, Rot, Spin;
            public bool Near;   // drawn in front of the bouquet
        }

        readonly Dictionary<string, Bitmap> _art = new Dictionary<string, Bitmap>();
        readonly Dictionary<(string, int), Bitmap> _scaled = new Dictionary<(string, int), Bitmap>();
        readonly List<Item> _layout;
        readonly List<Petal> _petals = new List<Petal>();
        readonly Random _rng = new Random();
        readonly Stopwatch _clock = Stopwatch.StartNew();
        readonly Timer _timer = new Timer { Interval = 15 };

        Bitmap _background;
        float _last, _spawnDebt;
        readonly float _bloomStart, _popAt, _titleAt;

        public Scene()
        {
            foreach (var name in typeof(Scene).Assembly.GetManifestResourceNames().Where(n => n.EndsWith(".png")))
                using (var s = typeof(Scene).Assembly.GetManifestResourceStream(name))
                    _art[Path.GetFileNameWithoutExtension(name)] = ToPremultiplied(new Bitmap(s));
            _layout = LoadLayout();

            _bloomStart = RiseStart + RiseTime;
            _popAt = _bloomStart + _layout.Where(i => i.Kind == "bloom").Max(i => i.Delay) + BloomTime * 0.6f;
            _titleAt = _popAt + 0.3f;

            Text = Program.Title;
            FormBorderStyle = FormBorderStyle.None;
            StartPosition = FormStartPosition.Manual;
            Bounds = Screen.PrimaryScreen.Bounds;
            BackColor = Color.FromArgb(52, 14, 44);
            TopMost = true;
            DoubleBuffered = true;
            KeyPreview = true;
            Opacity = 0;

            KeyDown += (_, e) => Close();
            MouseDown += (_, e) => Burst(e.X, e.Y);
            _timer.Tick += (_, __) => Tick();
            _timer.Start();
        }

        static Bitmap ToPremultiplied(Bitmap src)
        {
            var bmp = new Bitmap(src.Width, src.Height, PixelFormat.Format32bppPArgb);
            using (var g = Graphics.FromImage(bmp)) g.DrawImage(src, 0, 0, src.Width, src.Height);
            src.Dispose();
            return bmp;
        }

        static List<Item> LoadLayout()
        {
            using (var s = typeof(Scene).Assembly.GetManifestResourceStream("layout.txt"))
            using (var r = new StreamReader(s))
            {
                var items = new List<Item>();
                string line;
                while ((line = r.ReadLine()) != null)
                {
                    if (line.Trim().Length == 0 || line.StartsWith("#")) continue;
                    var p = line.Split((char[])null, StringSplitOptions.RemoveEmptyEntries);
                    float F(int i) => float.Parse(p[i], CultureInfo.InvariantCulture);
                    items.Add(new Item { Kind = p[0], Art = p[1], X = F(2), Y = F(3), Size = F(4), Turn = F(5), Delay = F(6) });
                }
                return items;
            }
        }

        /// <summary>The art at a given pixel height, scaled once with care and then reused.</summary>
        Bitmap Scaled(string art, int height)
        {
            height = Math.Max(4, height);
            if (_scaled.TryGetValue((art, height), out var hit)) return hit;
            var src = _art[art];
            int width = Math.Max(1, src.Width * height / src.Height);
            var bmp = new Bitmap(width, height, PixelFormat.Format32bppPArgb);
            using (var g = Graphics.FromImage(bmp))
            {
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                g.DrawImage(src, 0, 0, width, height);
            }
            _scaled[(art, height)] = bmp;
            return bmp;
        }

        float Now => (float)_clock.Elapsed.TotalSeconds;

        void Tick()
        {
            float t = Now, dt = Math.Min(0.05f, t - _last);
            _last = t;
            if (Opacity < 1) Opacity = Math.Min(1, t / 0.6);

            // The shower builds up over the first couple of seconds.
            float rate = 7f * Math.Min(1f, 0.3f + t / 2.5f);
            _spawnDebt += rate * dt;
            while (_spawnDebt >= 1 && _petals.Count < 90)
            {
                _spawnDebt -= 1;
                Spawn();
            }

            foreach (var p in _petals)
            {
                p.Vy += (p.Fall - p.Vy) * Math.Min(1, dt * 1.5f);   // settle to drifting speed
                p.Vx *= 1 - Math.Min(1, dt * 1.2f);
                p.X += (p.Vx + (float)Math.Sin(t * p.SwayRate + p.Phase) * p.Sway) * dt;
                p.Y += p.Vy * dt;
                p.Rot += p.Spin * dt;
            }
            int h = ClientSize.Height;
            _petals.RemoveAll(p => p.Y - p.Img.Height > h || p.X < -300 || p.X > ClientSize.Width + 300);

            Invalidate();
        }

        Petal NewPetal(float x, float y)
        {
            int h = ClientSize.Height;
            var art = Showers[_rng.Next(Showers.Length)];
            bool rose = art.StartsWith("rose");
            float size = h * (rose ? Rand(0.035f, 0.08f) : Rand(0.022f, 0.045f));
            return new Petal
            {
                Img = Scaled(art, (int)(size / 4) * 4),
                X = x,
                Y = y,
                Fall = h * Rand(0.07f, 0.16f) * (0.6f + size / (h * 0.08f) * 0.6f),
                Sway = h * Rand(0.02f, 0.06f),
                SwayRate = Rand(0.8f, 2f),
                Phase = Rand(0, 6.3f),
                Rot = Rand(0, 360),
                Spin = Rand(-90, 90),
                Near = size > h * 0.055f || (!rose && _rng.Next(3) == 0),
            };
        }

        void Spawn()
        {
            var p = NewPetal(Rand(0, ClientSize.Width), 0);
            p.Y = -p.Img.Height;
            p.Vy = p.Fall;
            _petals.Add(p);
        }

        void Burst(float x, float y)
        {
            int h = ClientSize.Height;
            for (int i = 0; i < 28; i++)
            {
                var p = NewPetal(x, y);
                double a = Rand(0, (float)(Math.PI * 2));
                float speed = h * Rand(0.25f, 0.7f);
                p.Vx = (float)Math.Cos(a) * speed;
                p.Vy = (float)Math.Sin(a) * speed - h * 0.2f;
                p.Near = true;
                _petals.Add(p);
            }
        }

        float Rand(float lo, float hi) => lo + (float)_rng.NextDouble() * (hi - lo);

        static float Clamp01(float v) => v < 0 ? 0 : v > 1 ? 1 : v;
        static float EaseOutCubic(float p) => 1 - (float)Math.Pow(1 - p, 3);

        static float EaseOutBack(float p)
        {
            const float c = 1.9f;
            return 1 + (c + 1) * (float)Math.Pow(p - 1, 3) + c * (float)Math.Pow(p - 1, 2);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g = e.Graphics;
            int w = ClientSize.Width, h = ClientSize.Height;
            if (_background == null || _background.Size != ClientSize) _background = PaintBackground(w, h);
            g.DrawImageUnscaled(_background, 0, 0);

            g.InterpolationMode = InterpolationMode.Bilinear;
            g.PixelOffsetMode = PixelOffsetMode.Half;
            g.SmoothingMode = SmoothingMode.AntiAlias;

            float t = Now;
            foreach (var p in _petals) if (!p.Near) DrawPetal(g, p);
            DrawBouquet(g, t, w, h);
            foreach (var p in _petals) if (p.Near) DrawPetal(g, p);
            DrawWords(g, t, w, h);
        }

        static void DrawPetal(Graphics g, Petal p)
        {
            var state = g.Save();
            g.TranslateTransform(p.X, p.Y);
            g.RotateTransform(p.Rot);
            g.DrawImage(p.Img, -p.Img.Width / 2f, -p.Img.Height / 2f, p.Img.Width, p.Img.Height);
            g.Restore(state);
        }

        void DrawBouquet(Graphics g, float t, int w, int h)
        {
            float S = h * 0.78f;
            float top = h * 0.17f, cx = w / 2f;

            float rise = EaseOutCubic(Clamp01((t - RiseStart) / RiseTime));
            float lift = (1 - rise) * h;

            var outer = g.Save();
            // Sway gently from where the stems are held.
            g.TranslateTransform(cx, top + S * 0.95f + lift);
            g.RotateTransform((float)Math.Sin(t * 0.9) * 2.2f * rise);
            g.TranslateTransform(-cx, -(top + S * 0.95f));

            for (int i = 0; i < _layout.Count; i++)
            {
                var it = _layout[i];
                float scale = 1, wobble = 0;
                if (it.Kind == "bloom")
                {
                    float p = Clamp01((t - _bloomStart - it.Delay) / BloomTime);
                    if (p <= 0) continue;
                    scale = EaseOutBack(p);
                    wobble = (1 - p) * -40 + (float)Math.Sin(t * 1.4 + i * 1.7) * 2.5f;
                }
                else if (it.Kind == "pop")
                {
                    float p = Clamp01((t - _popAt) / PopTime);
                    if (p <= 0) continue;
                    scale = EaseOutBack(p);
                }
                if (scale <= 0.01f) continue;

                var img = Scaled(it.Art, (int)(it.Size * S));
                var state = g.Save();
                g.TranslateTransform(cx + (it.X - 0.5f) * S, top + it.Y * S);
                g.RotateTransform(it.Turn + wobble);
                g.ScaleTransform(scale, scale);
                g.DrawImage(img, -img.Width / 2f, -img.Height / 2f, img.Width, img.Height);
                g.Restore(state);
            }
            g.Restore(outer);
        }

        void DrawWords(Graphics g, float t, int w, int h)
        {
            float fade = Clamp01((t - _titleAt) / 1.5f);
            if (fade > 0)
            {
                float rise = (1 - EaseOutCubic(fade)) * h * 0.03f;
                DrawGlowText(g, Program.Title, ScriptFont(), h * 0.085f, new PointF(w / 2f, h * 0.075f + rise), fade);
                DrawGlowText(g, Program.Subtitle, "Segoe UI Light", h * 0.026f, new PointF(w / 2f, h * 0.135f + rise), fade * 0.85f);
            }

            float hint = Clamp01((t - _titleAt - 2.5f) / 1.5f) * 0.45f;
            if (hint > 0)
                using (var f = new Font("Segoe UI", h * 0.014f, GraphicsUnit.Pixel))
                using (var b = new SolidBrush(Color.FromArgb((int)(255 * hint), 255, 230, 240)))
                using (var fmt = new StringFormat { Alignment = StringAlignment.Center })
                    g.DrawString("click anywhere for more petals  ·  press Esc to close", f, b, w / 2f, h * 0.965f, fmt);
        }

        static string ScriptFont()
        {
            foreach (var name in new[] { "Segoe Script", "Gabriola", "Segoe UI Light" })
                using (var f = new Font(name, 10))
                    if (f.Name == name) return name;
            return FontFamily.GenericSerif.Name;
        }

        static void DrawGlowText(Graphics g, string text, string family, float px, PointF at, float alpha)
        {
            using (var path = new GraphicsPath())
            using (var fmt = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
            using (var ff = new FontFamily(family))
            {
                path.AddString(text, ff, (int)FontStyle.Regular, px, at, fmt);
                for (int i = 4; i >= 1; i--)
                    using (var pen = new Pen(Color.FromArgb((int)(28 * alpha), 255, 120, 180), px * 0.045f * i) { LineJoin = LineJoin.Round })
                        g.DrawPath(pen, path);
                using (var fill = new SolidBrush(Color.FromArgb((int)(255 * alpha), 255, 245, 250)))
                    g.FillPath(fill, path);
            }
        }

        Bitmap PaintBackground(int w, int h)
        {
            var bmp = new Bitmap(w, h, PixelFormat.Format32bppPArgb);
            using (var g = Graphics.FromImage(bmp))
            {
                using (var b = new LinearGradientBrush(new Rectangle(0, 0, w, h), Color.FromArgb(52, 14, 44), Color.FromArgb(142, 58, 104), 90f))
                    g.FillRectangle(b, 0, 0, w, h);

                // A soft pink glow behind the bouquet.
                using (var path = new GraphicsPath())
                {
                    path.AddEllipse(w / 2f - h * 0.55f, h * 0.05f, h * 1.1f, h * 0.95f);
                    using (var glow = new PathGradientBrush(path) { CenterColor = Color.FromArgb(90, 255, 150, 200), SurroundColors = new[] { Color.FromArgb(0, 255, 150, 200) } })
                        g.FillPath(glow, path);
                }

                // Out-of-focus sparkles.
                var rng = new Random(7);
                var dot = _art["dot"];
                for (int i = 0; i < 40; i++)
                {
                    float size = h * (0.02f + (float)rng.NextDouble() * 0.07f);
                    var attrs = new ImageAttributes();
                    attrs.SetColorMatrix(new ColorMatrix { Matrix00 = 1f, Matrix11 = 0.85f, Matrix22 = 0.92f, Matrix33 = 0.08f + (float)rng.NextDouble() * 0.18f });
                    g.DrawImage(dot, new Rectangle((int)(rng.NextDouble() * w), (int)(rng.NextDouble() * h), (int)size, (int)size),
                        0, 0, dot.Width, dot.Height, GraphicsUnit.Pixel, attrs);
                }
            }
            return bmp;
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                _timer.Dispose();
                _background?.Dispose();
                foreach (var b in _art.Values.Concat(_scaled.Values)) b.Dispose();
            }
            base.Dispose(disposing);
        }
    }
}
