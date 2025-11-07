"""
Auto Cleanup Manager
Handles graceful shutdown of all background resources (MQTT, timers, threads)
"""

from typing import List, Tuple, Any


class AutoCleanupManager:
    """
    Centralized cleanup handler for application shutdown.
    Ensures all background threads, connections, and timers are stopped properly.
    """
    
    def __init__(self):
        """Initialize cleanup manager with empty resource list"""
        self.resources: List[Tuple[Any, str]] = []
        self._cleaned_up = False
    
    def register(self, resource: Any, cleanup_method: str = "close"):
        """
        Register a resource that needs cleanup on exit.
        
        Args:
            resource: Object with cleanup method (e.g., MQTT client, timer, database)
            cleanup_method: Name of the cleanup method to call (default: "close")
                           Common methods: "close", "disconnect", "stop", "cleanup"
        
        Example:
            cleanup_manager.register(mqtt_client, "disconnect")
            cleanup_manager.register(timer, "stop")
            cleanup_manager.register(database, "close")
        """
        if resource is not None:
            self.resources.append((resource, cleanup_method))
            print(f"[Cleanup] Registered: {resource.__class__.__name__}.{cleanup_method}()")
    
    def cleanup(self):
        """
        Execute cleanup for all registered resources.
        Safe to call multiple times - will only execute once.
        """
        if self._cleaned_up:
            print("[Cleanup] Already cleaned up, skipping...")
            return
        
        print(f"[Cleanup] Starting cleanup for {len(self.resources)} resource(s)...")
        
        for resource, method_name in self.resources:
            try:
                # Check if the method exists
                if hasattr(resource, method_name):
                    method = getattr(resource, method_name)
                    
                    # Call the cleanup method
                    if callable(method):
                        method()
                        print(f"[Cleanup] ✓ {resource.__class__.__name__}.{method_name}() executed")
                    else:
                        print(f"[Cleanup] ✗ {method_name} is not callable on {resource.__class__.__name__}")
                else:
                    print(f"[Cleanup] ✗ {resource.__class__.__name__} has no method '{method_name}'")
                    
            except Exception as e:
                # Continue cleanup even if one resource fails
                print(f"[Cleanup] ✗ Error cleaning {resource.__class__.__name__}: {e}")
        
        self._cleaned_up = True
        print("[Cleanup] Cleanup completed")
    
    def is_cleaned_up(self) -> bool:
        """Check if cleanup has been performed"""
        return self._cleaned_up
    
    def reset(self):
        """Reset cleanup state (mainly for testing)"""
        self._cleaned_up = False
        print("[Cleanup] Reset - ready for new cleanup cycle")


# Singleton instance for global access (optional)
_global_cleanup_manager = None


def get_global_cleanup_manager() -> AutoCleanupManager:
    """
    Get or create the global cleanup manager instance.
    Useful for registering cleanup from anywhere in the application.
    
    Returns:
        AutoCleanupManager: Global singleton instance
    """
    global _global_cleanup_manager
    if _global_cleanup_manager is None:
        _global_cleanup_manager = AutoCleanupManager()
    return _global_cleanup_manager
