"""Common: rules and names that client, backend and frontend share.

Rule of the architecture (decision 0012): client, backend and frontend never
import each other. Whatever more than one of them needs lives here. This
package itself imports nothing from the other three.
"""
