using System.Diagnostics;
using System.Reflection;
using System.Windows;
using System.Windows.Controls;
using Agje.Core.Fonts;

namespace Agje.App;

public partial class MainWindow : Window
{
    private List<FontInfo> _fonts = [];

    public MainWindow()
    {
        InitializeComponent();
        Summary.Text = $"Version {Assembly.GetExecutingAssembly().GetName().Version?.ToString(3)}";
        Loaded += async (_, _) => await ScanAsync();
    }

    private async Task ScanAsync()
    {
        Rescan.IsEnabled = false;
        Status.Text = "Scanning fonts";
        var watch = Stopwatch.StartNew();
        try
        {
            _fonts = await Task.Run(() => FontScanner.Scan(FontScanner.DefaultDirectories()));
            ShowFonts();
            Status.Text += $" Scanned in {watch.Elapsed.TotalSeconds:F1} s.";
        }
        catch (Exception e)
        {
            Status.Text = $"Font scan failed: {e.Message}";
        }
        Rescan.IsEnabled = true;
    }

    private void ShowFonts()
    {
        var shown = _fonts.Where(f => f.Name.Contains(Search.Text, StringComparison.OrdinalIgnoreCase)).ToList();
        FontList.ItemsSource = shown;
        Status.Text = $"{shown.Count} of {_fonts.Count} fonts.";
    }

    private void OnSearch(object sender, TextChangedEventArgs e) => ShowFonts();

    private async void OnRescan(object sender, RoutedEventArgs e) => await ScanAsync();
}
