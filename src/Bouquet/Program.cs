using System;
using System.Windows.Forms;

namespace Bouquet
{
    static class Program
    {
        // The words that fade in above the bouquet.
        public const string Title = "For you";
        public const string Subtitle = "a bouquet that never wilts";

        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new Scene());
        }
    }
}
