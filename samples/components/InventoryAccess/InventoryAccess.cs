using System;
using vc.Ifx.Component;
using Microsoft.Extensions.Logging;

namespace vc.Agentic.Samples.Components.InventoryAccess;

/// <summary>Illustrates component initialization with a typed base logger.</summary>
/// <param name="loggerFactory">The factory used to create the component logger.</param>
public class InventoryAccess(ILoggerFactory loggerFactory)
    : ComponentBase<InventoryAccess>(
        (loggerFactory ?? throw new ArgumentNullException(nameof(loggerFactory)))
            .CreateLogger<InventoryAccess>()),
      IInventoryAccess
{
}
